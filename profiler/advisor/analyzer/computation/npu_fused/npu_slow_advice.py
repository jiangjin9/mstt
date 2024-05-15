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
from abc import ABC
import multiprocessing

import pandas as pd

from profiler.advisor.analyzer.computation.npu_fused.compute_advice_base import ComputeAdviceBase
from profiler.advisor.analyzer.computation.npu_fused.op_perf import OpPerfFactory
from profiler.advisor.common import constant as const
from profiler.advisor.common.constant import PerfColor
from profiler.advisor.common.trace_view_json import TraceViewJson
from profiler.advisor.common.constant import Constant
from profiler.advisor.display.html.render import HTMLRender
from profiler.advisor.result.result import OptimizeResult
from profiler.advisor.result.item import OptimizeItem, OptimizeRecord


class NpuSlowAnalyzer(ComputeAdviceBase, ABC):
    OP_PERF_SHEET = "op_perf"
    npu_slow_advice = "NPU_SLOW_ADVICE"

    def __init__(self, collection_path: str, n_processes: int = 1, cann_version=const.DEFAULT_CANN_VERSION,
                 torch_version=const.DEFAULT_TORCH_VERSION, **kwargs):
        super().__init__(collection_path, n_processes, cann_version, torch_version, **kwargs)
        self.kernel_details_path = ""
        self.data = pd.DataFrame()
    
    @staticmethod
    def save_to_excel(data: pd.DataFrame, file_path: str) -> None:
        writer = pd.ExcelWriter(file_path, engine="xlsxwriter", mode="w")
        data.index.name = Constant.TITLE.INDEX
        data.to_excel(writer, index=True, sheet_name=NpuSlowAnalyzer.OP_PERF_SHEET)
        NpuSlowAnalyzer.color_sheet(data, writer.book, writer.sheets[NpuSlowAnalyzer.OP_PERF_SHEET])
        writer.sheets[NpuSlowAnalyzer.OP_PERF_SHEET].freeze_panes = "A2"
        writer.close()

    @staticmethod
    def color_sheet(data: pd.DataFrame, workbook, worksheet):
        color_rgb = {
            PerfColor.GREEN.name: workbook.add_format({'bg_color': '#C6EFCE'}),
            PerfColor.YELLOW.name: workbook.add_format({'bg_color': '#FFEB9C'}),
            PerfColor.RED.name: workbook.add_format({'bg_color': '#FFC7CE'}),
        }
        for row in data.iterrows():
            color = row[1][Constant.TITLE.COLOR]
            fill_format = color_rgb.get(color)
            if not fill_format:
                continue
            worksheet.set_row(row[0] + 1, None, fill_format)
    
    @staticmethod
    def update_op_row(row: tuple):
        return OpPerfFactory.build(row[1]).update()
    
    def get_call_stack(self, data: pd.DataFrame, index_id: int, ts_col: str) -> str:
        if not self.has_callstack():
            print("There is no call stack info, please set 'with_stack=True'")
            return ""
        trace_json = TraceViewJson(self.trace_view_path)
        return trace_json.get_call_stack(data, index_id, ts_col)
    
    def run(self):
        if not self.path_check():
            return self.data
        self.process()
        return self.data
    
    def process(self):
        self.data = pd.read_csv(self.kernel_details_path, dtype={"Start Time(us)": str})
        # 去除末尾的\t分隔符
        self.data["Start Time(us)"] = self.data["Start Time(us)"].apply(lambda x: x[:-1])
        pool = multiprocessing.Pool(multiprocessing.cpu_count())
        result = pool.map(self.update_op_row, self.data.iterrows())
        pool.close()
        self.data = pd.DataFrame(result)

    def optimize(self):
        if not self.path_check():
            return self.data
        self.process()

    def make_record(self):
        """
        make record for what and how to optimize
        """
        optimization_item = OptimizeItem(
            NpuSlowAnalyzer.npu_slow_advice,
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
                                         title=NpuSlowAnalyzer.npu_slow_advice,
                                         template_dir="templates",
                                         template_name="cluster_analysis.html",
                                         cann_version=self.cann_version,
                                         torch_version=self.torch_version,
                                         result=result_for_html)
