#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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

from typing import Callable

from msprobe.pytorch.api_accuracy_checker.run_ut.distributed_bench_function import \
    mock_broadcast
from msprobe.pytorch.api_accuracy_checker.run_ut.distributed_compare_function import \
    compare_broadcast
from msprobe.core.common.const import DistributedCheckConst


class DistributedFunctionRegistry:
    def __init__(self):
        self.compare_functions = {}
        self.bench_functions = {}
        
    def register_compare_function(self, api_name: str, function: Callable):
        self.compare_functions[api_name] = function
        
    def register_bench_function(self, api_name: str, function: Callable):
        self.bench_functions[api_name] = function
        
    def get_compare_function(self, api_name: str) -> Callable:
        if not self.compare_functions.get(api_name):
            raise Exception("No compare function registered for api: {}".format(api_name))
        return self.compare_functions.get(api_name)
        
    def get_bench_function(self, api_name: str) -> Callable:
        if not self.bench_functions.get(api_name):
            raise Exception("No benchmark function registered for api: {}".format(api_name))
        return self.bench_functions.get(api_name)


distributed_func_registry = DistributedFunctionRegistry()
distributed_func_registry.register_bench_function(DistributedCheckConst.BROADCAST, mock_broadcast)
distributed_func_registry.register_compare_function(DistributedCheckConst.BROADCAST, compare_broadcast)

