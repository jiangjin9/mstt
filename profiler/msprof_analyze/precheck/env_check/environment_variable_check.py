# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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
from msprof_analyze.precheck.env_check.environment_check import SoftwareCheck


class EnvironmentVariableCheck(SoftwareCheck):
    CHECK_TYPE = "env_variable"

    def __init__(self, args):
        super().__init__(args)

    def collect(self):
        pass

    def analyze(self):
        pass
