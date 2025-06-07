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

import os
from abc import ABC, abstractmethod
from typing import Dict

from acs_msprobe.tools.log import logger


class Dataset(ABC):
    def __init__(self, input_path, *args, **kwargs):
        if input_path is None or not os.path.exists(input_path):
            raise FileNotFoundError(f"Dataset file {input_path} not found.")
        self.input_path = os.path.abspath(os.path.join(input_path))
        self.dataset: Dict = {}
        logger.debug("Init %s with input_path: %s", self.__class__.__name__, self.input_path)

    def __len__(self):
        return len(self.dataset)

    @abstractmethod
    def parse(self, *args, **kwargs):
        raise NotImplementedError("parse method not implemented.")