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
    mock_broadcast, mock_reduce, mock_scatter, mock_all_gather, mock_all_to_all, \
    mock_all_to_all_single
from msprobe.pytorch.api_accuracy_checker.run_ut.distributed_compare_function import \
    compare_broadcast, compare_all_reduce, compare_scatter, \
    compare_all_gather, compare_all_to_all, compare_all_to_all_single
from msprobe.core.common.const import DistributedCheckConst


class DistributedFunctionRegistry:
    def __init__(self):
        self.compare_functions = {}
        self.bench_functions = {}
        self.support_api_list = [DistributedCheckConst.BROADCAST, DistributedCheckConst.ALL_REDUCE,
                                 DistributedCheckConst.SCATTER, DistributedCheckConst.ALL_GATHER,
                                 DistributedCheckConst.ALL_TO_ALL, DistributedCheckConst.ALL_TO_ALL_SINGLE]
        
    def register_compare_function(self, api_name: str, function: Callable):
        self.compare_functions[api_name] = function
        
    def register_bench_function(self, api_name: str, function: Callable):
        self.bench_functions[api_name] = function
    
    def register_functions(self, functions_dict):
        for api_name, (bench_function, compare_function) in functions_dict.items():
            self.register_bench_function(api_name, bench_function)
            self.register_compare_function(api_name, compare_function)
        
    def get_compare_function(self, api_name: str) -> Callable:
        if not self.compare_functions.get(api_name):
            raise Exception("No compare function registered for api: {}".format(api_name))
        return self.compare_functions.get(api_name)
        
    def get_bench_function(self, api_name: str) -> Callable:
        if not self.bench_functions.get(api_name):
            raise Exception("No benchmark function registered for api: {}".format(api_name))
        return self.bench_functions.get(api_name)


functions_map = {
    DistributedCheckConst.BROADCAST: (mock_broadcast, compare_broadcast),
    DistributedCheckConst.ALL_REDUCE: (mock_reduce, compare_all_reduce),
    DistributedCheckConst.SCATTER: (mock_scatter, compare_scatter),
    DistributedCheckConst.ALL_GATHER: (mock_all_gather, compare_all_gather),
    DistributedCheckConst.ALL_TO_ALL: (mock_all_to_all, compare_all_to_all),
    DistributedCheckConst.ALL_TO_ALL_SINGLE: (mock_all_to_all_single, compare_all_to_all_single)
}
distributed_func_registry = DistributedFunctionRegistry()
distributed_func_registry.register_functions(functions_map)
