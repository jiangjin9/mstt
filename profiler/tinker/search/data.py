# -*- coding: utf-8 -*-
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

""" search 过程中的数据类
"""
from dataclasses import dataclass
from typing import List, Dict

from tinker.utils.block_args import BlockArgs
from tinker.utils.profile_args import ProfileArgs


@dataclass(frozen=True)
class ParallelStrategy:
    """
    完整并行策略参数，用作key
    """
    mbs: int
    dp: int
    gbs: int
    pp: int
    tp: int
    sp: int
    ep: int
    zero: int
    rc: int
    is_moe: int
    # 数字间用逗号隔离，如 1,3,5,7
    num_layers: str


@dataclass(frozen=True)
class Metrics:
    """
    性能数据
    """
    time_costs: list
    mem_costs: list
    time_cost: float
    mem_cost: float


@dataclass(frozen=True)
class TaskParam:
    """
    任务维度的参数，作为非均匀区间划分时的传参
    """
    pp: int
    cost_model_args: Dict[str, int]
    profiled_args: ProfileArgs
    blocks: List[BlockArgs]


@dataclass(frozen=True)
class SearchIntervalResult:
    """
    给定一个task_param，应当产生一个 非均匀区间，以及对应的性能结果
    """
    interval_layer_list: list
    time_costs: list
    mem_costs: list


@dataclass(frozen=True)
class StageData:
    """
    用于存储动规过程中的数据
    """
    num_npu_before: int
    stage_time_max_min: float
    num_layer_list: list
    stage_mem_max: float
