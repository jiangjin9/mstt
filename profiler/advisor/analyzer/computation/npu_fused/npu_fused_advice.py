# Copyright (c) 2023, Huawei Technologies Co., Ltd.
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

import os
from abc import ABC

import pandas as pd

from profiler.advisor.analyzer.computation.npu_fused.compute_advice_base import ComputeAdviceBase
from profiler.advisor.analyzer.computation.npu_fused.csv_analyzer import CSVAnalyzer
from profiler.advisor.analyzer.computation.npu_fused.json_analyzer import JSONAnalyzer
from profiler.advisor.common import constant as const
from profiler.advisor.result.item import OptimizeItem, OptimizeRecord


class NpuFusedAdvice(ComputeAdviceBase, ABC, ):
    NPU_FUSED_ADVICE = "npu_fused_advice"

    def __init__(self, collection_path: str, n_processes: int = 1, cann_version=const.DEFAULT_CANN_VERSION,
                 torch_version=const.DEFAULT_TORCH_VERSION, **kwargs):
        super().__init__(collection_path, n_processes, cann_version, torch_version, **kwargs)
        self.cur_data = dict()
        self.cur_bottleneck = str()
        self.cur_advice = str()
        self.kernel_details_path = ""
        self.call_stack = None

    def run(self):
        if not self.path_check():
            return self.output_format_data
        self.process()
        self.output()
        return self.output_format_data

    def process(self):
        csv_analyzer = CSVAnalyzer(self.kernel_details_path)
        all_pattern_data = csv_analyzer.process()
        all_pattern_data = all_pattern_data.sort_values(by='duration sum(us)', ascending=False)
        filter_data = all_pattern_data.get(all_pattern_data.get("duration sum(us)", 0) > 0)
        if not self.has_callstack():
            print("[Warning] No call stack info found, advice will be incomplete")
            self.cur_data = filter_data
        else:
            json_analyzer = JSONAnalyzer(self.trace_view_path)
            custom_code = json_analyzer.get_custom_code(filter_data, "first_timestamp", "custom code")
            self.cur_data = pd.concat([filter_data, custom_code], axis=1)
        op_num = len(self.cur_data.index)
        op_dur = filter_data["duration sum(us)"].sum()
        if op_num > 0:
            index = 0
            self.cur_bottleneck = f"The computing time of fusable op is {round(op_dur, 2)} ms."
            self.cur_advice = ""
            for _, row in self.cur_data.iterrows():
                advice = f"Advice {index}:\n"
                cur_op = "[" + ", ".join(row.loc["pattern"]) + "]"
                npu_fused_op = row.loc["pattern_name"]
                advice += f"Replace {cur_op} with {npu_fused_op}. "
                if self.call_stack:
                    advice += f"This pattern first happened in: \n{row['custom code']}"
                if index != op_num - 1:
                    advice += "\n"
                index += 1
                self.cur_advice += advice

    def optimize(self):
        if not self.path_check():
            return self.output_format_data
        self.process()
        self.output()
        return self.output_format_data

    def make_record(self):
        """
        make record for what and how to optimize
        """
        optimization_item = OptimizeItem(
            NpuFusedAdvice.NPU_FUSED_ADVICE,
            self.bottleneck_str,
            self.cur_advices
        )
        self.result.add(OptimizeRecord(optimization_item))

        # self.result.add_detail(const.BOTTLENECK,  self.bottleneck_table["headers"], self.bottleneck_table["data"][0])
        # for data_type, data in self.cur_data.items():
        #     if data:
        #         self.result.add_detail(const.DATA + data_type, self.cur_data_table[data_type]["headers"], self.cur_data_table[data_type]["data"][0])

    def make_render(self):
        result_for_html = {
            "Description" : self.cur_bottleneck,
            "suggestion" : self.cur_advice,
            "details" : [{}]
        }

        self.html_render.render_template(key="cluster",
                                         title=NpuFusedAdvice.NPU_FUSED_ADVICE,
                                         template_dir="templates",
                                         template_name="cluster_analysis.html",
                                         cann_version=self.cann_version,
                                         torch_version=self.torch_version,
                                         result=result_for_html)
