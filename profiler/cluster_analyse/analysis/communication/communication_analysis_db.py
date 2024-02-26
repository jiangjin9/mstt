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

from analysis.base_analysis import BaseAnalysis
from common_func.constant import Constant


class CommunicationAnalysisDB(BaseAnalysis):
    def __init__(self, params: any):
        super().__init__(params)
        self.communication_time_info = params.get(Constant.COMM_DATA_DICT, {}).get(Constant.COMMUNICATION_TIME_INFO)
        self.communication_bandwidth_info = params.get(Constant.COMM_DATA_DICT, {}).get(
            Constant.COMMUNICATION_BANDWIDTH_INFO)

    def run(self):
        pass
