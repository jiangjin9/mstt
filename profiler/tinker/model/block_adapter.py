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


class BlockAdapter(ABC):
    def __init__(self, name, module):
        self.name = name
        self.module = module
        self.output_name = self.get_output_name()

    @abstractmethod
    def origin_forward(self, *args, **kwargs):
        """原生前向逻辑，其中若截断了原有前向，则需要手动确定后续逻辑要用的张量，作为返回值返回"""
        pass

    @abstractmethod
    def get_output_name(self):
        """指定`origin_forward`返回张量的字符串名称，供匹配到下个子图的输入张量"""
        return None

    @abstractmethod
    def weight_module(self):
        """返回该block中会占用显存的module"""
        pass

    @abstractmethod
    def copy_method_module(self, other):
        """将`self.module`中被`origin_forward`使用的方法和module复制到other中"""
        pass
    