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

from analysis.communication.communication_analysis_db import CommunicationAnalysisDB
from analysis.communication.communication_analysis_json import CommunicationJsonAnalysis
from common_func.constant import Constant


class CommunicationAnalysisGenerator:

    GROUP_MAP = {
        Constant.DB: CommunicationAnalysisDB,
        Constant.TEXT: CommunicationJsonAnalysis
    }

    def __init__(self, params: dict):
        self.generator = self.GROUP_MAP[params[Constant.DATA_TYPE]](params)

    def run(self):
        self.generator.run()
