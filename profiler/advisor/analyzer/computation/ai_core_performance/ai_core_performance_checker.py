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
import os
from functools import reduce

from profiler.advisor.dataset.profiling.profiling_dataset import ProfilingDataset
from profiler.advisor.result.item import OptimizeItem, OptimizeRecord
from profiler.advisor.result.result import OptimizeResult
from profiler.prof_common.additional_args_manager import AdditionalArgsManager
from profiler.prof_common.file_manager import FileManager

logger = logging.getLogger()


class AICorePerformanceChecker:
    """
        operator performance checker
    """
    _CHECKER = "AICorePerformanceChecker"
    CUBE_OPERATOR_MEMORY_SIZE_MB = 100
    INNER_AXIS_256 = 256
    INNER_AXIS_128 = 128

    def __init__(self):

        self.result = dict()
        self.ai_core_performance_issues = False
        self.desc = ""
        self.cube_dict = {}
        self.fa_dict = {}
        self.fa_list = []
        self.vector_dict = {}
        self.load_aicore_perf_rules()

    def load_aicore_perf_rules(self):
        language = AdditionalArgsManager().language
        rule_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))),
            "rules",
            language,
            "aicore_performance.yaml"
        )

        if not os.path.exists(rule_path):
            logger.warning("Skip analyze aicpu issues, because %s does not exist.", rule_path)

        self.language = language
        self.aicore_rules = FileManager.read_yaml_file(rule_path)
        self._CUBE_PROBLEM = self.aicore_rules.get("cube_problem")
        self._FA_PROBLEM = self.aicore_rules.get("fa_problem")
        self._VECTOR_PROBLEM = self.aicore_rules.get("vector_problem")
        self.desc = self.aicore_rules.get("description")
        self._BOUND_DESC = self.aicore_rules.get("bound_description")
        self._OPTI_DESC = self.aicore_rules.get("optimization_description")
        self._AFFINITY_DESC = self.aicore_rules.get("affinity_description")
        self._CUBE_AFFINITY_DESC = self.aicore_rules.get("cube_affinity_desc")
        self._FA_AFFINITY_DESC_TYPE1 = self.aicore_rules.get("fa_affinity_desc_type1")
        self._FA_AFFINITY_DESC_TYPE2 = self.aicore_rules.get("fa_affinity_desc_type2")
        self._FA_AFFINITY_DESC_TYPE3 = self.aicore_rules.get("fa_affinity_desc_type3")
        self.suggestion = self.aicore_rules.get("suggestion")
        self._AFFINITY_SUGGESTION = self.aicore_rules.get("affinity_suggestion")
        self._BOUND_SUGGESTION = self.aicore_rules.get("bound_suggestion")
        self._OPTI_SUGGESTION = self.aicore_rules.get("optimization_suggestion")
        self._OPERATOR_RULES = {"cube_operators": self.aicore_rules.get("cube_operators"),
                                "fa_operators": self.aicore_rules.get("fa_operators"),
                                "vector_operators": self.aicore_rules.get("vector_operators")}

    def data_filter(self, profiling_dataset: ProfilingDataset):
        if not self.check_task_list(profiling_dataset):
            return

        operator_list = profiling_dataset.op_summary.op_list
        total_duration = sum(float(operator.task_duration) for operator in operator_list)
        cube_memory_dict = {}
        vector_type_dict = {}

        for op in operator_list:
            shapes = op.input_shapes[1:-1] + "-" + op.output_shapes[1:-1]
            # preliminary filter cube operator
            if op.task_type == "AI_CORE" and "matmul" in op.op_type.lower():
                cube_memory_dict.setdefault(op.op_name, {}).setdefault(shapes, 0)
                cube_memory_dict[op.op_name][shapes] += self.memory_size(op)
                continue

            # preliminary filter vector operator
            if op.task_type in ["AI_VECTOR_CORE", "MIX_AIV"]:
                vector_type_dict.setdefault(op.op_type, set()).add(op)
                continue

            # filter fa operator
            if op.op_type == "FlashAttentionScore":
                self.fa_dict.setdefault(op.op_name, set()).add(shapes)
                self.fa_list.append(op)
            elif op.op_type == "FlashAttentionScoreGrad":
                self.fa_dict.setdefault(op.op_name, set()).add(shapes + "-grad")
                self.fa_list.append(op)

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
        memory = 0
        input_shapes = operator.input_shapes[1:-1].split(";")
        output_shapes = operator.output_shapes[1:-1]
        for shapes in input_shapes:
            if not "," in shapes and shapes != "":
                # 多的一维是 bias ，预先乘2
                memory += int(shapes) * 2
                continue
            memory += reduce(lambda x, y: x * y, map(int, shapes.split(",")))
        memory += reduce(lambda x, y: x * y, map(int, output_shapes.split(",")))

        return memory * 2 / 1024 / 1024

    def check_ai_core_performance(self, promoting_dataset: ProfilingDataset):
        """
        :Param profiling_dataset: dataset of operator performance from kernel_details.csv
        """
        try:
            self.result["cube"] = self.check_cube_operator(promoting_dataset)
        except (IndexError, ValueError, AttributeError) as e:
            logger.error(f"Failed to check ai core performance cube operator, {e}.")
            self.result["cube"] = []

        try:
            self.result["fa"] = self.check_fa_operator(promoting_dataset)
        except (IndexError, ValueError, AttributeError) as e:
            logger.error(f"Failed to check ai core performance fa operator, {e}.")
            self.result["fa"] = []

        try:
            self.result["vector"] = self.check_vector_operator(promoting_dataset)
        except (IndexError, ValueError, AttributeError) as e:
            logger.error(f"Failed to check ai core performance vector operator, {e}.")
            self.result["vector"] = []

        if not any([self.result["cube"], self.result["fa"], self.result["vector"]]):
            self.ai_core_performance_issues = False

    def check_cube_operator(self, profiling_dataset: ProfilingDataset):
        cube_dict = self.cube_dict
        suggestion = self._CUBE_AFFINITY_DESC
        optimization_queue = []
        bound_queue = []
        affinity_queue = []
        operator_list = self._get_operator_list(cube_dict, profiling_dataset)
        for op in cube_dict:
            for shape in cube_dict[op]:
                dtype = None
                shape_duration = 0.
                affinity_flag = self._check_cube_inner_axis(shape)
                if not affinity_flag:
                    for operator in operator_list:
                        if (operator.op_name == op and
                                operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                            dtype = operator.input_data_types
                            shape_duration += float(operator.task_duration)
                    affinity_queue.append({
                        "op_name": op,
                        "shape": shape.split("-")[0],
                        "dtype": dtype,
                        "duration": shape_duration,
                        "suggestion": suggestion})
                else:
                    shap_list = [operator for operator in operator_list if
                                 operator.op_name == op and
                                 operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape]
                    shape_duration = sum(float(operator.task_duration) for operator in shap_list)
                    dtype = shap_list[0].input_data_types if shap_list else None
                    aic_mac_ratio, aic_mte2_ratio, length = 0., 0., 0
                    for operator in shap_list:
                        try:
                            aic_mac_ratio += float(operator.aic_mac_ratio)
                            aic_mte2_ratio += float(operator.aic_mte2_ratio)
                            length += 1
                        except ValueError:
                            continue
                    aic_mac_ratio = self.safe_divide(aic_mac_ratio, length)
                    aic_mte2_ratio = self.safe_divide(aic_mte2_ratio, length)
                    if aic_mac_ratio is None or aic_mte2_ratio is None:
                        continue
                    bound = ""
                    optimization = 0.
                    aic_mac_ratio_rule, aic_mte2_ratio_rule = None, None
                    for operator_rule in self._OPERATOR_RULES["cube_operators"]:
                        if operator_rule["target"] == "aic_mac_ratio":
                            aic_mac_ratio_rule = operator_rule
                        elif operator_rule["target"] == "aic_mte2_ratio":
                            aic_mte2_ratio_rule = operator_rule
                    if (aic_mac_ratio >= aic_mac_ratio_rule["threshold"]
                            and aic_mte2_ratio >= aic_mte2_ratio_rule["threshold"]):
                        bound = aic_mac_ratio_rule["bound"] + "_and_" + aic_mte2_ratio_rule["bound"] + "_bound"
                    elif aic_mac_ratio >= aic_mte2_ratio_rule["threshold"]:
                        bound = aic_mac_ratio_rule["bound"]
                    elif aic_mte2_ratio >= aic_mte2_ratio_rule["threshold"]:
                        bound = aic_mte2_ratio_rule["bound"]
                    else:
                        optimization = max(aic_mac_ratio_rule["threshold"] - aic_mac_ratio,
                                           aic_mte2_ratio_rule["threshold"] - aic_mte2_ratio)
                    if bound:
                        bound_queue.append({
                            "op_name": op,
                            "shape": shape.split("-")[0],
                            "dtype": dtype,
                            "bound": bound,
                            "duration": shape_duration})
                    else:
                        optimization_queue.append({
                            "op_name": op,
                            "shape": shape.split("-")[0],
                            "dtype": dtype,
                            "optimization": round(optimization * 100, 2)})
        return [sorted(optimization_queue, key=lambda x: x["optimization"], reverse=True)[:5],
                sorted(bound_queue, key=lambda x: x["duration"], reverse=True)[:5],
                sorted(affinity_queue, key=lambda x: x["duration"], reverse=True)[:5]]

    @staticmethod
    def _get_operator_list(cube_dict, profiling_dataset):
        operator_list = []
        for op in profiling_dataset.op_summary.op_list:
            if op.op_name in cube_dict:
                key = op.input_shapes[1:-1] + "-" + op.output_shapes[1:-1]
                if key in cube_dict[op.op_name]:
                    operator_list.append(op)
        return operator_list

    def _check_cube_inner_axis(self, shape):
        # 判断输入shape内轴是否为256的倍数
        if (len(shape.split("-")[0].split(";")[0].split(","))) == 4:
            # NZ格式
            shapes = shape.split("-")[0].split(";")
            b = int(shapes[0].split(",")[1])
            c = int(shapes[0].split(",")[2])

            f = int(shapes[1].split(",")[1])
            g = int(shapes[1].split(",")[2])
            return (b * c % self.INNER_AXIS_256 == 0) and (f * g % self.INNER_AXIS_256 == 0)
        else:
            # ND格式
            shapes = shape.split("-")[0].split(";")
            l = int(shapes[0].split(",")[1])
            k = int(shapes[1].split(",")[1])
            return (l % self.INNER_AXIS_256 == 0) and (k % self.INNER_AXIS_256 == 0)

    def check_fa_operator(self, profiling_dataset: ProfilingDataset):
        fa_list = self.fa_list
        fa_dict = self.fa_dict
        optimization_queue = []
        bound_queue = []
        affinity_queue = []
        # 不亲和算子筛选
        for op in fa_dict:
            for shape in fa_dict[op]:
                affinity_flag, dtype, shape_duration, suggestion = self._check_fa_inner_axis(fa_list, op, shape)
                if affinity_flag:
                    # 不亲和算子 计算耗时，加入affinity_queue
                    affinity_queue.append({
                        "op_name": op,
                        "shape": shape.split("-")[0],
                        "dtype": dtype,
                        "suggestion": suggestion,
                        "duration": shape_duration})
                else:
                    # 处理bound算子和优化算子
                    aiv_vec_ratio, aic_fixpipe_ratio, aic_mte2_ratio, optimization = 0., 0., 0., 0.
                    bound = ""
                    length = 0
                    if len(shape.split("-")) > 2:
                        for operator in fa_list:
                            if (operator.op_name == op and
                                    operator.input_shapes[1:-1] + "-" +
                                    operator.output_shapes[1:-1] + "-grad" == shape):
                                try:
                                    aic_fixpipe_ratio += float(operator.aic_fixpipe_ratio)
                                    aic_mte2_ratio += float(operator.aic_mte2_ratio)
                                    shape_duration += float(operator.task_duration)
                                    dtype = operator.input_data_types
                                    length += 1
                                except ValueError:
                                    continue
                        aic_fixpipe_ratio = self.safe_divide(aic_fixpipe_ratio, length)
                        aic_mte2_ratio = self.safe_divide(aic_mte2_ratio, length)
                        if aic_mte2_ratio is None or aic_fixpipe_ratio is None:
                            continue
                        aic_fixpipe_ratio_rule, aic_mte2_ratio_rule = None, None
                        for rule in self._OPERATOR_RULES["fa_operators"]:
                            if rule["target"] == "aic_fixpipe_ratio":
                                aic_fixpipe_ratio_rule = rule
                            elif rule["target"] == "aic_mte2_ratio":
                                aic_mte2_ratio_rule = rule
                        if (aic_mte2_ratio >= aic_mte2_ratio_rule["threshold"] and
                                aic_fixpipe_ratio >= aic_fixpipe_ratio_rule["threshold"]):
                            bound = aic_fixpipe_ratio_rule["bound"] + "_and_" + aic_mte2_ratio_rule["bound"] + "_bound"
                        elif aic_mte2_ratio >= aic_mte2_ratio_rule["threshold"]:
                            bound = aic_mte2_ratio_rule["bound"]
                        elif aic_fixpipe_ratio >= aic_fixpipe_ratio_rule["threshold"]:
                            bound = aic_fixpipe_ratio_rule["bound"]
                        else:
                            optimization = max(aic_fixpipe_ratio_rule["threshold"] - aic_fixpipe_ratio,
                                               aic_mte2_ratio_rule["threshold"] - aic_mte2_ratio)
                    else:
                        for operator in fa_list:
                            if (operator.op_name == op and
                                    operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                                try:
                                    aiv_vec_ratio += float(operator.aiv_vec_ratio)
                                    aic_mte2_ratio += float(operator.aic_mte2_ratio)
                                    shape_duration += float(operator.task_duration)
                                    length += 1
                                except ValueError:
                                    continue
                        aiv_vec_ratio = self.safe_divide(aiv_vec_ratio, length)
                        aic_mte2_ratio = self.safe_divide(aic_mte2_ratio, length)
                        if aiv_vec_ratio is None or aic_mte2_ratio is None:
                            continue
                        aiv_vec_ratio_rule, aic_mte2_ratio_rule = None, None
                        for rule in self._OPERATOR_RULES["fa_operators"]:
                            if rule["target"] == "aiv_vec_ratio":
                                aiv_vec_ratio_rule = rule
                            elif rule["target"] == "aic_mte2_ratio":
                                aic_mte2_ratio_rule = rule
                        if (aic_mte2_ratio >= aic_mte2_ratio_rule["threshold"]
                                and aiv_vec_ratio >= aiv_vec_ratio_rule["threshold"]):
                            bound = aic_mte2_ratio_rule["bound"] + "_and_" + aiv_vec_ratio_rule["bound"] + "_bound"
                        elif aic_mte2_ratio >= aic_mte2_ratio_rule["threshold"]:
                            bound = aic_mte2_ratio_rule["bound"]
                        elif aiv_vec_ratio >= aiv_vec_ratio_rule["threshold"]:
                            bound = aiv_vec_ratio_rule["bound"]
                        else:
                            optimization = max(aiv_vec_ratio_rule["threshold"] - aiv_vec_ratio,
                                               aic_mte2_ratio_rule["threshold"] - aic_mte2_ratio)
                    if bound:
                        bound_queue.append({
                            "op_name": op,
                            "shape": shape.split("-")[0],
                            "dtype": dtype,
                            "bound": bound,
                            "duration": shape_duration})
                    else:
                        optimization_queue.append({
                            "op_name": op,
                            "shape": shape.split("-")[0],
                            "dtype": dtype,
                            "optimization": round(optimization * 100, 2)})

        return [sorted(optimization_queue, key=lambda x: x["optimization"], reverse=True)[:5],
                sorted(bound_queue, key=lambda x: x["duration"], reverse=True)[:5],
                sorted(affinity_queue, key=lambda x: x["duration"], reverse=True)[:5]]

    def _check_fa_inner_axis(self, fa_list, op, shape):
        shape_duration = 0.
        affinity_flag = False
        dtype = None
        suggestion = ""
        if "varlen" in op.lower():
            # 处理变长算子 如果不亲和则affinity_flag为False
            inner_axis = int(shape.split("-")[0].split(";")[0].split(",")[2])
            if inner_axis % self.INNER_AXIS_128 != 0:
                affinity_flag = True
                suggestion = self._FA_AFFINITY_DESC_TYPE1
                for operator in fa_list:
                    if (operator.op_name == op and
                            operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                        shape_duration += float(operator.task_duration)
                        dtype = operator.input_data_types
        else:
            # 处理定长算子 如果不亲和则affinity_flag为False
            head_dim = 0
            seq_len = int(shape.split("-")[1].split(";")[0].split(",")[2])
            input_first_tensor = shape.split("-")[0].split(";")[0].split(",")
            if len(input_first_tensor) == 3:
                head_dim = int(input_first_tensor[2]) / int(shape.split("-")[1].split(";")[0].split(",")[1])
            else:
                head_dim = int(input_first_tensor[3])
            if head_dim % self.INNER_AXIS_128 != 0 and seq_len % self.INNER_AXIS_128 != 0:
                affinity_flag = True
                suggestion = self._FA_AFFINITY_DESC_TYPE3
            elif head_dim % self.INNER_AXIS_128 != 0:
                affinity_flag = True
                suggestion = self._FA_AFFINITY_DESC_TYPE1
            elif seq_len % self.INNER_AXIS_128 != 0:
                affinity_flag = True
                suggestion = self._FA_AFFINITY_DESC_TYPE2
            if affinity_flag:
                for operator in fa_list:
                    if (operator.op_name == op and
                            operator.input_shapes[1:-1] + "-" +
                            operator.output_shapes[1:-1] == shape):
                        shape_duration += float(operator.task_duration)
                        dtype = operator.input_data_types
        return affinity_flag, dtype, shape_duration, suggestion

    def check_vector_operator(self, profiling_dataset: ProfilingDataset):
        vector_dict = self.vector_dict
        optimization_queue = []
        bound_queue = []
        vector_list = self._get_vector_list(profiling_dataset, vector_dict)
        for op_name in vector_dict:
            for shape in vector_dict[op_name]:
                aiv_vec_ratio, aiv_mte2_ratio, aiv_mte3_ratio, shape_duration, optimization = 0., 0., 0., 0., 0.
                length = 0
                bound, dtype = "", ""
                for operator in vector_list:
                    if (operator.op_name == op_name and
                            operator.input_shapes[1:-1] + "-" + operator.output_shapes[1:-1] == shape):
                        try:
                            aiv_vec_ratio += float(operator.aiv_vec_ratio)
                            aiv_mte2_ratio += float(operator.aiv_mte2_ratio)
                            aiv_mte3_ratio += float(operator.aiv_mte3_ratio)
                            shape_duration += float(operator.task_duration)
                            dtype = operator.input_data_types
                            length += 1
                        except ValueError:
                            continue
                aiv_vec_ratio = self.safe_divide(aiv_vec_ratio, length)
                aiv_mte2_ratio = self.safe_divide(aiv_mte2_ratio, length)
                aiv_mte3_ratio = self.safe_divide(aiv_mte3_ratio, length)
                if aiv_vec_ratio is None or aiv_mte2_ratio is None or aiv_mte3_ratio is None:
                    continue
                aiv_vec_ratio_rule, aiv_mte2_ratio_rule, aiv_mte3_ratio_rule, total_rule = None, None, None, None
                for operator_rule in self._OPERATOR_RULES["vector_operators"]:
                    if operator_rule["target"] == "aiv_vec_ratio":
                        aiv_vec_ratio_rule = operator_rule
                    elif operator_rule["target"] == "aic_mte2_ratio":
                        aiv_mte2_ratio_rule = operator_rule
                    elif operator_rule["target"] == "aic_mte3_ratio":
                        aiv_mte3_ratio_rule = operator_rule
                    elif operator_rule["target"] == "total":
                        total_rule = operator_rule
                if aiv_vec_ratio + aiv_mte2_ratio + aiv_mte3_ratio >= total_rule["threshold"]:
                    bound = total_rule["bound"]
                elif aiv_mte2_ratio >= aiv_mte2_ratio_rule["threshold"]:
                    bound = aiv_mte2_ratio_rule["bound"]
                elif aiv_mte3_ratio >= aiv_mte3_ratio_rule["threshold"]:
                    bound = aiv_mte3_ratio_rule["bound"]
                elif aiv_vec_ratio >= aiv_vec_ratio_rule["threshold"]:
                    bound = aiv_vec_ratio_rule["bound"]
                else:
                    optimization = max(aiv_vec_ratio_rule["threshold"] - aiv_vec_ratio,
                                       aiv_mte2_ratio_rule["threshold"] - aiv_mte2_ratio,
                                       aiv_mte3_ratio_rule["threshold"] - aiv_mte3_ratio)
                if bound:
                    bound_queue.append({
                        "op_name": op_name,
                        "shape": shape.split("-")[0],
                        "bound": bound,
                        "dtype": dtype,
                        "duration": shape_duration})
                else:
                    optimization_queue.append({
                        "op_name": op_name,
                        "shape": shape.split("-")[0],
                        "dtype": dtype,
                        "optimization": round(optimization * 100, 2)})
        return [sorted(optimization_queue, key=lambda x: x["optimization"], reverse=True)[:5],
                sorted(bound_queue, key=lambda x: x["duration"], reverse=True)[:5]]

    @staticmethod
    def _get_vector_list(profiling_dataset, vector_dict):
        vector_list = []
        for op_name in vector_dict:
            for shape in vector_dict[op_name]:
                for operator in profiling_dataset.op_summary.op_list:
                    if operator.op_name == op_name and operator.input_shapes[1:-1] + "-" + operator.output_shapes[
                                                                                           1:-1] == shape:
                        vector_list.extend([operator])
        return vector_list

    def make_record(self, result: OptimizeResult):
        """
        make record for what and how to optimize
        """
        if not self.ai_core_performance_issues:
            return self.ai_core_performance_issues

        suggestion_keys = ['opti', 'bound', 'affinity']
        cube_desc = dict.fromkeys(suggestion_keys, "")
        fa_desc = dict.fromkeys(suggestion_keys, "")
        vector_desc = dict.fromkeys(suggestion_keys, "")
        if any(self.result["cube"]):
            optimization_item = OptimizeItem(self._CUBE_PROBLEM, self.desc, [self.suggestion])
            result.add(OptimizeRecord(optimization_item))
            headers = [
                "Type",
                "Description and Suggestion",
            ]
            result.add_detail(self._CUBE_PROBLEM, headers=headers)
            for cube_opti_issue in self.result["cube"][0]:
                opti_sugg = self._OPTI_SUGGESTION.format(**cube_opti_issue)
                cube_desc["opti"] += opti_sugg
            if cube_desc["opti"]:
                result.add_detail(self._CUBE_PROBLEM, detail=[self._OPTI_DESC, cube_desc["opti"]])
            for cube_bound_issue in self.result["cube"][1]:
                bound_sugg = self._BOUND_SUGGESTION.format(**cube_bound_issue)
                cube_desc["bound"] += bound_sugg
            if cube_desc["bound"]:
                result.add_detail(self._CUBE_PROBLEM, detail=[self._BOUND_DESC, cube_desc["bound"]])
            for cube_affinity_issue in self.result["cube"][2]:
                affinity_sugg = self._AFFINITY_SUGGESTION.format(**cube_affinity_issue)
                cube_desc["affinity"] += affinity_sugg
            if cube_desc["affinity"]:
                result.add_detail(self._CUBE_PROBLEM, detail=[self._AFFINITY_DESC, cube_desc["affinity"]])

        if any(self.result["fa"]):
            optimization_item = OptimizeItem(self._FA_PROBLEM, self.desc, [self.suggestion])
            result.add(OptimizeRecord(optimization_item))
            headers = [
                "Type",
                "Description and Suggestion",
            ]
            result.add_detail(self._FA_PROBLEM, headers=headers)
            for fa_opti_issue in self.result["fa"][0]:
                opti_sugg = self._OPTI_SUGGESTION.format(**fa_opti_issue)
                fa_desc["opti"] += opti_sugg
            if fa_desc["opti"]:
                result.add_detail(self._FA_PROBLEM, detail=[self._OPTI_DESC, fa_desc["opti"]])
            for fa_bound_issue in self.result["fa"][1]:
                bound_sugg = self._BOUND_SUGGESTION.format(**fa_bound_issue)
                fa_desc["bound"] += bound_sugg
            if fa_desc["bound"]:
                result.add_detail(self._FA_PROBLEM, detail=[self._BOUND_DESC, fa_desc["bound"]])
            for fa_affinity_issue in self.result["fa"][2]:
                affinity_sugg = self._AFFINITY_SUGGESTION.format(**fa_affinity_issue)
                fa_desc["affinity"] += affinity_sugg
            if fa_desc["affinity"]:
                result.add_detail(self._FA_PROBLEM, detail=[self._AFFINITY_DESC, fa_desc["affinity"]])

        if any(self.result["vector"]):
            optimization_item = OptimizeItem(self._VECTOR_PROBLEM, self.desc, [self.suggestion])
            result.add(OptimizeRecord(optimization_item))
            headers = [
                "Type",
                "Description and Suggestion",
            ]
            result.add_detail(self._VECTOR_PROBLEM, headers=headers)
            for vector_opti_issue in self.result["vector"][0]:
                opti_sugg = self._OPTI_SUGGESTION.format(**vector_opti_issue)
                vector_desc["opti"] += opti_sugg
            if vector_desc["opti"]:
                result.add_detail(self._VECTOR_PROBLEM, detail=[self._OPTI_DESC, vector_desc["opti"]])
            for vector_bound_issue in self.result["vector"][1]:
                bound_sugg = self._BOUND_SUGGESTION.format(**vector_bound_issue)
                vector_desc["bound"] += bound_sugg
            if vector_desc["bound"]:
                result.add_detail(self._VECTOR_PROBLEM, detail=[self._BOUND_DESC, vector_desc["bound"]])
        return True

    def make_render(self, html_render, add_render_list=True, **kwargs):
        if not self.ai_core_performance_issues:
            return self.ai_core_performance_issues

        priority = kwargs.get("priority")
        return html_render.render_template(key="computation",
                                           template_dir="templates",
                                           template_name="ai_core_performance.html",
                                           format_result=self.result,
                                           language=self.language,
                                           add_render_list=add_render_list,
                                           priority_background_color=priority,
                                           rank=kwargs.get("rank"))

    def check_task_list(self, profiling_dataset: ProfilingDataset) -> bool:
        if not hasattr(profiling_dataset, "op_summary"):
            logger.warning("Skip %s checker because of not containing %s", self._CHECKER, "op summary")
            return False
        if not hasattr(profiling_dataset.op_summary, "op_list"):
            logger.warning("Skip %s checker because of not containing %s", self._CHECKER, "op_list")
            return False
        if (not hasattr(profiling_dataset.op_summary.op_list[0], "input_shapes") or
                not hasattr(profiling_dataset.op_summary.op_list[0], "input_data_types")):
            logger.warning("Skip %s checker because of not containing input datas", self._CHECKER)
            return False
        return True

    @staticmethod
    def safe_divide(numerator, denominator):
        if denominator == 0:
            logger.warning("Warning: Division by zero is not allowed.")
            return None
        return numerator / denominator
