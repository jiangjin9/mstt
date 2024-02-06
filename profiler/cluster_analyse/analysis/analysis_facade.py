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

from multiprocessing import Pool
from analysis.communication_analysis import CommunicationAnalysis
from analysis.step_trace_time_analysis import StepTraceTimeAnalysis
from analysis.communication_analysis import CommMatrixAnalysis
from common_func.constant import Constant 


class AnalysisFacade:
    analysis_module = {CommunicationAnalysis, StepTraceTimeAnalysis, CommMatrixAnalysis}

    def __init__(self, param: dict):
        self.param = param

    def cluster_analyze(self):
        # 多个profiler用多进程处理
        with Pool(processes=len(self.analysis_module)) as pool:
            results = [pool.apply_async(analysis(self.param).run) for analysis in self.analysis_module]
            outputs = [result.get() for result in results]
            for i in outputs:
                if i != 1:
                    return 
            print(f"[INFO] Cluster analysis success! Result is saved to {self.param.get(Constant.COLLECTION_PATH)}")
            