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
from abc import ABC, abstractmethod


class EnvironmentCheck(ABC):
    CHECK_TYPE = ""

    def __init__(self, args):
        self.output = args.output

    @staticmethod
    def analyze(data_path: str, **kwargs):
        pass

    def init(self):
        pass

    def uninit(self):
        pass

    @abstractmethod
    def collect(self, data_path: str):
        pass


class HardwareCheck(EnvironmentCheck):
    def __init__(self, args):
        super().__init__(args)

    @staticmethod
    def analyze(data_path: str, **kwargs):
        pass

    @abstractmethod
    def collect(self, data_path: str):
        pass


class SoftwareCheck(EnvironmentCheck):
    def __init__(self, args):
        super().__init__(args)

    @staticmethod
    def analyze(data_path: str, **kwargs):
        pass

    @abstractmethod
    def collect(self, data_path: str):
        pass
