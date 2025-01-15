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
from queue import PriorityQueue

from profiler.advisor.config.config import Config
from profiler.advisor.dataset.profiling.profiling_dataset import ProfilingDataset
from profiler.advisor.dataset.timeline_event_dataset import ComputationAnalysisDataset
from profiler.advisor.display.prompt.base_prompt import BasePrompt
from profiler.advisor.result.item import OptimizeItem, OptimizeRecord
from profiler.advisor.result.result import OptimizeResult
from profiler.advisor.utils.utils import convert_to_float
from profiler.prof_common.additional_args_manager import AdditionalArgsManager

logger = logging.getLogger()


class AICorePerformanceChecker:
    """
        operator performance checker
    """
    # DECREASE_FREQ_RATIO = 0.05
    # SHOW_TOPK_OPS = 10
    # TOTAL_DURATION_INDEX = 2
    # DECREASE_FREQ_RATIO_INDEX = 3
    _ITEMS = [
        "op_name", "op_type", "task_duration", "input_shapes", "input_data_types", "input_formats", "output_shapes",
        "output_data_types", "output_formats"
    ]
    _CHECKER = "AICorePerformanceChecker"
    CUBE_OPERATOR_MEMORY_SIZE_MB = 100

    def __init__(self):

        self.ai_core_performance_issues = False
        self.desc = ""
        self.suggestions = ""
        self.decrease_freq_ops = []
        self.headers = []
        self.op_freq = None
        self.rank = None
        self.stage = None
        self.cube_dict = {}
        self.fa_dict = {}
        self.vector_dict = {}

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
            elif op.op_type == "FlashAttentionScore" and "varlen" in op.op_name.lower():
                self.fa_dict.setdefault(op.op_name, set()).add(shapes)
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

    def memory_size(self, operator):
        input_shapes = operator.input_shapes[1:-1].split(";")
        memory = sum(int(shape.split(",")[0]) * int(shape.split(",")[1]) for shape in input_shapes)
        memory += int(operator.output_shapes[1:-1].split(",")[0]) * int(operator.output_shapes[1:-1].split(",")[1])
        return memory * 2 / 1024 / 1024

    def check_ai_core_performance(self):
        """
        :Param profiling_dataset: dataset of operator performance from kernel_details.csv
        """
        if self.cube_list:
            self.check_cube_operator()
        if self.fa_list:
            self.check_fa_operator()
        if self.vector_list:
            self.check_vector_operator()

    def check_cube_operator(self):
        cube_dict = self.cube_dict
        performance_queue = PriorityQueue()
        bound_queue = PriorityQueue()
        affinity_queue = PriorityQueue()
        for name in cube_dict:
            cube_list = cube_dict[name]
            for shape in cube_list:
                pass

        # for operator in cube_list:

        pass

    def check_fa_operator(self):
        pass

    def check_vector_operator(self):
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
        if not hasattr(profiling_dataset.op_summary, "task_dict") or hasattr(profiling_dataset.op_summary, "op_list"):
            logger.warning("Skip %s checker because of not containing %s", self._CHECKER, "op summary")
            return False
        return True
