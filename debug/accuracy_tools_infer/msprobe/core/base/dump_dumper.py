# Copyright (c) 2025-2025 Huawei Technologies Co., Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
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

from msprobe.utils.constants import MsgConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.hijack import release


class BaseDumper(ABC):
    def __init__(self, data_mode):
        self.data_mode = data_mode
        self.data_for_save = {}
        self.input_map = {}
        self.output_map = {}
        self.handler = []
        self._data_iter = None

    @staticmethod
    def through_nodes(nodes, node_name, in_or_out, data_map):
        for i, item in enumerate(nodes):
            if isinstance(item, str):
                args_name = item
            elif hasattr(item, "name"):
                args_name = item.name
            else:
                raise MsprobeException(MsgConst.INVALID_DATA_TYPE, "Unsupported node type.")
            res = [node_name, in_or_out, args_name, i, data_map.get(args_name)]
            yield res

    @abstractmethod
    def register_hook(self):
        pass

    def release_hook(self):
        for handler_hex in self.handler:
            release(handler_hex)
