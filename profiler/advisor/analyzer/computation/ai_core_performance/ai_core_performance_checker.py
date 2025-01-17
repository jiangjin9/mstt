# Copyright (c) 2024, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import logging

from profiler.advisor.dataset.profiling.profiling_dataset import ProfilingDataset
from profiler.advisor.display.prompt.base_prompt import BasePrompt
from profiler.advisor.result.item import OptimizeItem, OptimizeRecord
from profiler.advisor.result.result import OptimizeResult

logger = logging.getLogger()


class AICorePerformanceChecker:
    """
        operator performance checker
    """
    _CHECKER = "AICorePerformanceChecker"
    CUBE_OPERATOR_MEMORY_SIZE_MB = 100

    def __init__(self):

        self.ai_core_performance_issues = False
        self.desc = ""
        self.suggestions = ""
        self.cube_dict = {}
        self.cube_list = []
        self.fa_dict = {}
        self.fa_list = []
        self.vector_dict = {}
        self.vector_list = []

    def data_filter(self, profiling_dataset: ProfilingDataset):
        if not self.check_task_dict(profiling_dataset):
            return
        operator_list = profiling_dataset.op_summary.op_list
        total_duration = sum(float(operator.task_duration) for operator in operator_list)
        cube_memory_dict = {}
        vector_type_dict = {}
        # filter cube operator and fa operator
        for op in operator_list:
            shapes = op.input_shapes[1:-1] + "-" + op.output_shapes[1:-1]
            if op.task_type == "AI_CORE" and "matmul" in op.op_type.lower():
                cube_memory_dict.setdefault(op.op_name, {}).setdefault(shapes, 0)
                cube_memory_dict[op.op_name][shapes] += self.memory_size(op)
            elif op.op_type == "FlashAttentionScore":
                self.fa_dict.setdefault(op.op_name, set()).add(shapes)
                self.fa_list.append(op)
            elif op.op_type == "FlashAttentionScoreGrad":
                self.fa_dict.setdefault(op.op_name, set()).add(shapes + "-grad")
                self.fa_list.append(op)
            elif op.task_type in ["AI_VECTOR_CORE", "MIX_AIV"]:
                vector_type_dict.setdefault(op.op_type, set()).add(op)

        # filter cube operator
        for op_name in cube_memory_dict:
            for shapes in cube_memory_dict[op_name]:
                if cube_memory_dict[op_name][shapes] >= self.CUBE_OPERATOR_MEMORY_SIZE_MB:
                    self.cube_dict.setdefault(op_name, set()).add(shapes)

        # filter vector operator
        for op_type in vector_type_dict:
            duration_group_by_time = sum(float(op.task_duration) for op in vector_type_dict[op_type])
            if (duration_group_by_time / total_duration) >= 0.01 or duration_group_by_time >= 1000000:
                for op in vector_type_dict[op_type]:
                    shapes = op.input_shapes[1:-1] + "-" + op.output_shapes[1:-1]
                    self.vector_dict.setdefault(op.op_name, set()).add(shapes)

        if any([self.cube_dict, self.fa_dict, self.vector_dict]):
            self.ai_core_performance_issues = True

    @staticmethod
    def memory_size(operator):
        input_shapes = operator.input_shapes[1:-1].split(";")
        memory = sum(int(shape.split(",")[0]) * int(shape.split(",")[1]) for shape in input_shapes)
        memory += int(operator.output_shapes[1:-1].split(",")[0]) * int(operator.output_shapes[1:-1].split(",")[1])
        return memory * 2 / 1024 / 1024

    def check_ai_core_performance(self, promoting_dataset: ProfilingDataset):
        """
        :Param profiling_dataset: dataset of operator performance from kernel_details.csv
        """
        self.result = dict()
        if self.cube_dict:
            self.result["cube"] = self.check_cube_operator(promoting_dataset)
        if self.fa_dict:
            self.result["fa"] = self.check_fa_operator(promoting_dataset)
        if self.vector_dict:
            self.result["vector"] = self.check_vector_operator(promoting_dataset)

    def check_cube_operator(self, profiling_dataset: ProfilingDataset):
        # todo 未处理ND、NZ格式
        cube_dict = self.cube_dict
        optimization_queue = []
        bound_queue = []
        affinity_queue = []
        operator_list = []
        for op in profiling_dataset.op_summary.op_list:
            if (op.op_name in cube_dict and
                    op.input_shapes[1:-1] + "-" + op.output_shapes[1:-1] in cube_dict[op.op_name]):
                operator_list.append(op)
        for op in cube_dict:
            shap_list = []
            for shape in cube_dict[op]:
                dtype = None
                shape_duration = 0.
                # 判断输入shape内轴是否为256的倍数
                affinity_flag = (int(shape.split("-")[0].split(";")[0].split(",")[1]) +
                                 int(shape.split("-")[0].split(";")[1].split(",")[0])) % 256 != 0
                if affinity_flag:
                    for operator in operator_list:
                        if (operator.op_name == op and
                                operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                            dtype = operator.input_data_types
                            shape_duration += float(operator.task_duration)
                    affinity_queue.append(
                        {"op_name": op, "shape": shape.split("-")[0], "dtype": dtype, "duration": shape_duration})
                    continue
                else:
                    for operator in operator_list:
                        if (operator.op_name == op and
                                operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                            shap_list.append(operator)
                            shape_duration += float(operator.task_duration)
                            dtype = operator.input_data_types
                    aic_mac_ratio = sum(float(operator.aic_mac_ratio) for operator in shap_list) / len(shap_list)
                    aic_mte2_ratio = sum(float(operator.aic_mte2_ratio) for operator in shap_list) / len(shap_list)
                    if (aic_mac_ratio >= 0.8) and aic_mte2_ratio >= 0.95:
                        bound_queue.append(
                            {"op_name": op,
                             "shape": shape.split("-")[0],
                             "dtype": dtype,
                             "bound": "mac_and_mte2_bound",
                             "duration": shape_duration})
                    elif aic_mac_ratio >= 0.8:
                        bound_queue.append(
                            {"op_name": op,
                             "shape": shape.split("-")[0],
                             "dtype": dtype,
                             "bound": "mac_bound",
                             "duration": shape_duration})
                    elif aic_mte2_ratio >= 0.95:
                        bound_queue.append(
                            {"op_name": op,
                             "shape": shape.split("-")[0],
                             "dtype": dtype,
                             "bound": "mte2_bound",
                             "duration": shape_duration})
                    else:
                        optimization_queue.append(
                            {"op_name": op,
                             "shape": shape.split("-")[0],
                             "dtype": dtype,
                             "optimization": max(0.8 - aic_mac_ratio, 0.95 - aic_mte2_ratio)})
        return [sorted(optimization_queue, key=lambda x: x["optimization"], reverse=True)[:5],
                sorted(bound_queue, key=lambda x: x["duration"], reverse=True)[:5],
                sorted(affinity_queue, key=lambda x: x["duration"], reverse=True)[:5]]

    def check_fa_operator(self, profiling_dataset: ProfilingDataset):
        fa_list = self.fa_list
        fa_dict = self.fa_dict
        optimization_queue = []
        bound_queue = []
        affinity_queue = []
        # 不亲和算子筛选
        for op in fa_dict:
            for shape in fa_dict[op]:
                affinity_flag = False
                shape_duration = 0.
                dtype = None
                suggestion = ""
                if "varlen" in op.lower():
                    # 处理变长算子 如果不亲和则affinity_flag为False
                    if shape.split("-")[0].split(";")[0].split(",")[2] % 128 != 0:
                        affinity_flag = True
                        suggestion = "D不能被128整除"
                        for operator in fa_list:
                            if (operator.op_name == op and
                                    operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                                shape_duration += float(operator.task_duration)
                                dtype = operator.input_data_types
                else:
                    # 处理定长算子 如果不亲和则affinity_flag为False
                    head_dim = 0
                    seq_len = int(shape.split("-")[1].split(";")[1].split(",")[2])
                    input_first_tensor = shape.split("-")[0].split(";")[0].split(",")
                    if len(input_first_tensor) == 3:
                        head_dim = int(input_first_tensor[2]) / int(shape.split("-")[1].split(";")[0].split(",")[1])
                    else:
                        head_dim = int(input_first_tensor[3])
                    if head_dim % 128 != 0 and seq_len % 128 != 0:
                        affinity_flag = True
                        suggestion = "D和S均不能被128整除"
                    elif head_dim % 128 != 0:
                        affinity_flag = True
                        suggestion = "D不能被128整除"
                    elif seq_len % 128 != 0:
                        affinity_flag = True
                        suggestion = "S不能被128整除"
                    if affinity_flag:
                        for operator in fa_list:
                            if (operator.op_name == op and
                                    operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                                shape_duration += float(operator.task_duration)
                                dtype = operator.input_data_types

                if affinity_flag:
                    # 不亲和算子 计算耗时，加入affinity_queue
                    affinity_queue.append(
                        {"op_name": op,
                         "shape": shape.split("-")[0],
                         "dtype": dtype,
                         "suggestion": suggestion,
                         "duration": shape_duration})
                    continue
                else:
                    # 处理bound算子和优化算子
                    aiv_vec_ratio = 0.
                    aic_fixpipe_ratio = 0.
                    aic_mte2_ratio = 0.
                    bound = ""
                    optimization = 0.
                    if len(shape.split("-")) > 2:
                        for operator in fa_list:
                            if (operator.op_name == op and
                                    operator.input_shapes[1:-1] + "-" + operator.output_shapes[
                                                                        1:-1] + "-grad" == shape):
                                aic_fixpipe_ratio += float(operator.aic_fixpipe_ratio)
                                aic_mte2_ratio += float(operator.aic_mte2_ratio)
                                shape_duration += float(operator.task_duration)
                        if aic_mte2_ratio >= 0.8 and aic_fixpipe_ratio >= 0.75:
                            bound = "mte2_and_fixpipe_bound"
                        elif aic_mte2_ratio >= 0.8:
                            bound = "mte2_bound"
                        elif aiv_vec_ratio >= 0.75:
                            bound = "vec_bound"
                        else:
                            optimization = max(0.8 - aic_mte2_ratio, 0.75 - aiv_vec_ratio)
                    else:
                        for operator in fa_list:
                            if (operator.op_name == op and
                                    operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                                aiv_vec_ratio += float(operator.aiv_vec_ratio)
                                aic_mte2_ratio += float(operator.aic_mte2_ratio)
                                shape_duration += float(operator.task_duration)
                        if aic_mte2_ratio >= 0.8 and aiv_vec_ratio >= 0.75:
                            bound = "mte2_and_vec_bound"
                        elif aic_mte2_ratio >= 0.8:
                            bound = "mte2_bound"
                        elif aiv_vec_ratio >= 0.75:
                            bound = "vec_bound"
                        else:
                            optimization = max(0.8 - aic_mte2_ratio, 0.75 - aiv_vec_ratio)
                    if bound:
                        bound_queue.append(
                            {"op_name": op,
                             "shape": shape.split("-")[0],
                             "dtype": dtype,
                             "bound": bound,
                             "duration": shape_duration})
                    else:
                        optimization_queue.append(
                            {"op_name": op,
                             "shape": shape.split("-")[0],
                             "dtype": dtype,
                             "optimization": optimization})

        return [sorted(optimization_queue, key=lambda x: x["optimization"], reverse=True)[:5],
                sorted(bound_queue, key=lambda x: x["duration"], reverse=True)[:5],
                sorted(affinity_queue, key=lambda x: x["duration"], reverse=True)[:5]]

    def check_vector_operator(self, profiling_dataset: ProfilingDataset):
        vector_dict = self.vector_dict
        vector_list = []
        optimization_queue = []
        bound_queue = []
        for op_name in vector_dict:
            for shape in vector_dict[op_name]:
                for operator in profiling_dataset.op_summary.op_list:
                    if (operator.op_name == op_name and
                            operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                        vector_list.append(operator)
        for op_name in vector_dict:
            for shape in vector_dict[op_name]:
                aiv_vec_ratio = 0.
                aiv_mte2_ratio = 0.
                aiv_mte3_ratio = 0.
                bound = ""
                shape_duration = 0.
                optimization = 0.
                dtype = ""
                for operator in vector_list:
                    if (operator.op_name == op_name and
                            operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                        aiv_vec_ratio += float(operator.aiv_vec_ratio)
                        aiv_mte2_ratio += float(operator.aiv_mte2_ratio)
                        aiv_mte3_ratio += float(operator.aiv_mte3_ratio)
                        shape_duration += float(operator.task_duration)
                        dtype = operator.input_data_types
                if aiv_vec_ratio + aiv_mte2_ratio + aiv_mte3_ratio >= 0.9:
                    bound = "vec_mte2_mte3_bound"
                elif aiv_mte2_ratio >= 0.7:
                    bound = "mte2_bound"
                elif aiv_mte3_ratio >= 0.7:
                    bound = "mte3_bound"
                elif aiv_vec_ratio >= 0.7:
                    bound = "vec_bound"
                else:
                    optimization = max(0.7 - aiv_vec_ratio, 0.7 - aiv_mte2_ratio, 0.7 - aiv_mte3_ratio)
                if bound:
                    bound_queue.append(
                        {"op_name": op_name,
                         "shape": shape,
                         "bound": bound,
                         "dtype": dtype,
                         "duration": shape_duration})
                else:
                    optimization_queue.append(
                        {"op_name": op_name,
                         "shape": shape,
                         "dtype": dtype,
                         "optimization": optimization})
        return [sorted(optimization_queue, key=lambda x: x["optimization"], reverse=True)[:5],
                sorted(bound_queue, key=lambda x: x["duration"], reverse=True)[:5]]

        pass

    def make_record(self, result: OptimizeResult):
        """
        make record for what and how to optimize
        """
        if not self.ai_core_freq_issues:
            return self.ai_core_freq_issues

        prompt_class = BasePrompt.get_prompt_class(self.__class__.__name__)

        problem = prompt_class.PROBLEM
        if self.rank is not None:
            problem += prompt_class.RANK_ID.format(self.rank)

        self.desc = prompt_class.DESCRIPTION.format(len(self.decrease_freq_ops), self.DECREASE_FREQ_RATIO)
        if self.rank:
            self.desc = prompt_class.RANK_DESCRIPTION.format(self.rank) + self.desc.lower()

        optimization_item = OptimizeItem(problem, self.desc, [prompt_class.SUGGESTION])
        result.add(OptimizeRecord(optimization_item))

        self.headers = [
            "Operator name",
            "Count",
            "Total duration(us)",
            "AI CORE frequency decreased ratio",
            "Average frequency",
            "Max frequency",
            "Min frequency",
        ]
        result.add_detail(problem, headers=self.headers)

        for row in self.decrease_freq_ops:
            result.add_detail(problem, detail=row)
        return True

    def make_render(self, html_render, add_render_list=True, **kwargs):
        if not self.ai_core_freq_issues:
            return self.ai_core_freq_issues

        priority = kwargs.get("priority")
        if self.SHOW_TOPK_OPS:
            self.desc += f" Only show {self.SHOW_TOPK_OPS} operators here, see latest mstt_advisor.xlsx for details."
        return html_render.render_template(key="computation",
                                           template_dir="templates",
                                           template_name="ai_core_performance.html",
                                           desc=self.desc,
                                           suggestion=self.suggestions,
                                           headers=self.headers,
                                           data=self.decrease_freq_ops[:self.SHOW_TOPK_OPS],
                                           add_render_list=add_render_list,
                                           priority_background_color=priority,
                                           rank=kwargs.get("rank"))

    def check_task_dict(self, profiling_dataset: ProfilingDataset) -> bool:
        if not hasattr(profiling_dataset, "op_summary"):
            logger.warning("Skip %s checker because of not containing %s", self._CHECKER, "op summary")
            return False
        if not hasattr(profiling_dataset.op_summary, "task_dict") or not hasattr(profiling_dataset.op_summary, "op_list"):
            logger.warning("Skip %s checker because of not containing %s", self._CHECKER, "op summary")
            return False
        return True
