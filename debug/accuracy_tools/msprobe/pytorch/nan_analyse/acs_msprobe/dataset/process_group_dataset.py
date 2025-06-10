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

import copy
from functools import partial
from typing import List, Callable, Any

from acs_msprobe.tools import const as constant
from acs_msprobe.tools.utils import get_current_rank, is_int_number, is_all_close, load_variable


class ProcessGroup:
    """
    用于存储ProcessGroup类数据格式,
    group_id表示通信组id,
    global_ranks表示该通信组内包含哪些rank节点
    local_order表示当前通信算子在当前rank相同的相同类型通信算子的出现顺序
    """
    __slots__ = ['group_id', 'global_ranks', "local_order"]

    def __init__(self, group_id: int, global_ranks: List):
        self.group_id = group_id
        self.global_ranks = global_ranks
        self.local_order = 0

    def __eq__(self, other):
        return self.global_ranks == other.global_ranks and self.local_order == other.local_order

    def update_local_order(self, current_rank: int):
        self.local_order = current_rank


class ProcessGroupCounter:
    def __init__(self):
        self.rank = -1
        self.group_mapping = {}

    def update(self, group: ProcessGroup, rank, dist_func_name):
        if self.rank == -1 or self.rank != rank:
            self.rank = rank
            self.group_mapping = {}
        dist_func = dist_func_name.split(constant.DELIMITER)[:2]
        key_name = constant.DELIMITER.join(dist_func) + "-" + \
                   "-".join([str(i) for i in group.global_ranks]) + "-" + \
                   str(group.group_id)
        if key_name not in self.group_mapping.keys():
            self.group_mapping[key_name] = 1
        else:
            self.group_mapping[key_name] += 1
        group.update_local_order(self.group_mapping[key_name])


class SummaryItem:
    __slots__ = ['api_name', 'line', 'stack_info', 'rank', 'input', 'output', 'group']
    REL_TOL = load_variable("CMP_REL_TOL", constant.CMP_REL_TOL, float)
    ABS_TOL = load_variable("CMP_ABS_TOL", constant.CMP_ABS_TOL, float)

    def __init__(self, api_name: str, line: int,
                 group=None,
                 rank: int = -1,
                 stack_info: str = None,
                 input_list: List = None,
                 output: List = None):
        self.api_name = api_name
        self.line = line
        self.group = group
        self.rank = rank
        self.stack_info = stack_info
        self.input = input_list if input_list is not None else []
        self.output = output if output is not None else []

    def is_empty(self):
        return self.api_name is None and self.line is None

    def is_distributed_api(self):
        return constant.DISTRIBUTED in self.api_name

    def get(self, key, default=None):
        return getattr(self, key) if hasattr(self, key) else default

    def __eq__(self, other):
        if self.api_name != other.api_name:
            return False

        if len(self.input) != len(other.input) or len(self.output) != len(other.output):
            return False

        cmp_res = True
        for _bench, _candidate in zip(self.input + self.output, other.input + other.output[:len(self.output)]):
            if isinstance(_bench, list) and len(_bench) > 0 and isinstance(_bench[0], tuple):
                _bench = _bench[0]
            if isinstance(_candidate, list) and len(_candidate) > 0 and isinstance(_candidate[0], tuple):
                _candidate = _candidate[0]
            cmp_res &= all([is_all_close(_bench[-1], _candidate[-1], self.REL_TOL, self.ABS_TOL)])
            if not cmp_res:
                break
        return cmp_res

    def is_equivalent(self, other, rel_tol=None, abs_tol=None):
        rel_tol = self.REL_TOL if rel_tol is None else rel_tol
        abs_tol = self.ABS_TOL if abs_tol is None else abs_tol

        if self.is_distributed_api():
            self.inplace_convert(self)
            self.inplace_convert(other)
        output_target_index = self.check_different_item(self.output, other.output,
                                                        rel_tol=rel_tol, abs_tol=abs_tol)
        return output_target_index == -1

    def check_different_item(self, bench_list: List[Any], candidate_list: List[Any],
                             rel_tol: float = None, abs_tol: float = None) -> int:
        # 从列表中找到第一个不相似的元素
        index = 0
        for _bench, _candidate in zip(bench_list, candidate_list):
            if isinstance(_bench, list) and len(_bench) > 0 and isinstance(_bench[0], tuple):
                _bench = _bench[0]
            if isinstance(_candidate, list) and len(_candidate) > 0 and isinstance(_candidate[0], tuple):
                _candidate = _candidate[0]
            try:
                if not all([is_all_close(_bench[-1], _candidate[-1], rel_tol, abs_tol)]):
                    return index
            except IndexError as e:
                raise IndexError(f"bench_list: {_bench}, candidate_list: {_candidate}") from e
            index += 1
        return -1

    def partial_compare(self) -> Callable:
        return partial(is_all_close, rel_tol=self.REL_TOL, abs_tol=self.ABS_TOL)

    def is_match(self, other):
        if self.api_name != other.api_name:
            return False
        if len(self.input) != len(other.input) or len(self.output) != len(other.output):
            return False
        cmp_res = True
        for _bench, _candidate in zip(self.input + self.output, other.input + other.output):
            if isinstance(_bench, list) and len(_bench) > 0 and isinstance(_bench[0], tuple):
                _bench = _bench[0]
            if isinstance(_candidate, list) and len(_candidate) > 0 and isinstance(_candidate[0], tuple):
                _candidate = _candidate[0]
            cmp_res &= _bench[1:3] == _candidate[1:3]
            if not cmp_res:
                break
        return cmp_res

    @staticmethod
    def inplace_convert(api_info):
        api_name = api_info.api_name
        for handler, dist_name_list in constant.DIST_MAPPING.items():
            for dist_name in dist_name_list:
                if dist_name not in api_name or hasattr(SummaryItem, handler):
                    continue
                getattr(SummaryItem, handler)(api_info)
                return

    @staticmethod
    def deepcopy_convert(api_info):
        api_info_copy = copy.deepcopy(api_info)
        api_name = api_info_copy.api_name
        for handler, dist_name_list in constant.DIST_MAPPING.items():
            for dist_name in dist_name_list:
                if dist_name not in api_name or not hasattr(SummaryItem, handler):
                    continue
                getattr(SummaryItem, handler)(api_info_copy)
        return api_info_copy

    @staticmethod
    def base_distributed_handler(api_info):
        # 大部分通信算子的第一个输入是输出的初始值，在compare中不需要关注
        if not isinstance(api_info.input, list) or len(api_info.input) <= 0:
            return
        api_info.input.pop(0)

    @staticmethod
    def broadcast_handler(api_info):
        src = api_info.input[1]
        current_rank: int = get_current_rank(api_info.rank)
        is_int, number = is_int_number(src)
        if is_int and number != current_rank:
            api_info.input = []

        return api_info

    @staticmethod
    def scatter_handler(api_info):
        src = api_info.input[2]
        current_rank: int = get_current_rank(api_info.rank)
        is_int, number = is_int_number(src)
        if is_int and number != current_rank:
            api_info.input = []

        return api_info

    @staticmethod
    def all_reduce_handler(api_info):
        return api_info

    @staticmethod
    def gather_handler(api_info):
        dst = api_info.input[2]
        current_rank: int = get_current_rank(api_info.rank)
        is_int, number = is_int_number(dst)
        if is_int and number != current_rank:
            api_info.output = []
        return api_info

    @staticmethod
    def reduce_handler(api_info):
        dst = api_info.input[1]
        current_rank: int = get_current_rank(api_info.rank)
        is_int, number = is_int_number(dst)
        if is_int and number != current_rank:
            api_info.output = []
        return api_info

    def __repr__(self):
        return f"\t【名称】:\t<{self.api_name}>\n\t" \
               f"【位置】:\t{self.line}\n\t" \
               f"【输入】:\t{self.input}\n\t" \
               f"【输出】:\t{self.output}"
