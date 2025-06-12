# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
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


from rich.live import Live

from acs_msprobe.analyzer.base_analyzer import Analyzer
from acs_msprobe.tools.utils import get_progress_table_and_progress
from acs_msprobe.dataset.msprobe_summary_dataset import SummaryStackDataset, SummaryItem
from acs_msprobe.result.analyzer_result import ResultCollector
from acs_msprobe.checker.factory import StaticApiHandlerFactory


class AnomalyAPIAnalyzer(Analyzer):
    def __init__(self, dump_dataset, stack_dataset=None):
        super().__init__(dump_dataset)
        self.stack_dataset = stack_dataset
        self.result_collector = ResultCollector()

    @property
    def analyzer_result(self):
        return self.result_collector

    def analyze(self):
        process_table, overall_progress, overall_task = (get_progress_table_and_progress(total_len=len(self.dataset),
                                                                                         title="总体分析进度"))
        with Live(process_table, refresh_per_second=5):
            for rank_id, api_list in self.dataset.dataset.items():
                if api_list is None:
                    continue
                unique_api_list = []

                for index, item in enumerate(api_list):
                    api_item = item.get("api_name")
                    result = StaticApiHandlerFactory.dispatch(api_name, api_list[index], dataset=self.dataset.dataset)
                    if not result:
                        continue
                    if self.stack_dataset is not None:
                        api_name = api_name.replace("backward", "forward")
                        api_name_valid = ".".join(api_name.split(".")[:2])
                        result.stack_info = self.stack_dataset.query(rank_id, api_name)
                        if (result.stack_info, api_name_valid) in unique_api_list:
                            continue
                        unique_api_list.append((result.stack_info, api_name_valid))
                    self.result_collector.add(result)
                overall_progress.advance(overall_task, advance=1)