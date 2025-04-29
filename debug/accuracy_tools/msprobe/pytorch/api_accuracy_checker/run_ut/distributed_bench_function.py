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

import torch

from msprobe.core.common.const import DistributedCheckConst
from msprobe.pytorch.api_accuracy_checker.common.utils import check_object_type
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import kahan_range
from msprobe.pytorch.api_accuracy_checker.run_ut.run_ut_utils import get_distributed_args


def sort_all_input(inputs):
    ranks = len(inputs)
    if ranks <= 1:
        return inputs
    combined_tensor = torch.stack(inputs)
    sorted_indices = torch.argsort(combined_tensor, descending=True, dim=0)
    combined_tensor = torch.gather(combined_tensor, 0, sorted_indices)
    sorted_inputs = [combined_tensor[i] for i in range(ranks)]
    return sorted_inputs


def reduce_sum(tensors):
    min_bound = torch.min(
        kahan_range(tensors, negative=False),
        kahan_range(tensors[::-1], negative=False),
    )
    max_bound = torch.max(
        kahan_range(tensors, negative=True), kahan_range(tensors[::-1], negative=True)
    )
    tensors_sorted = sort_all_input(tensors)
    min_sorted_bound = torch.min(
        kahan_range(tensors_sorted, negative=False),
        kahan_range(tensors_sorted[::-1], negative=False),
    )
    max_sorted_bound = torch.max(
        kahan_range(tensors_sorted, negative=True),
        kahan_range(tensors_sorted[::-1], negative=True),
    )
    return torch.min(min_bound, min_sorted_bound), torch.max(
        max_bound, max_sorted_bound
    )


def reduce_product(tensors):
    return torch.stack(tensors).prod(dim=0)


def reduce_min(tensors):
    return torch.stack(tensors).min(dim=0).values


def reduce_max(tensors):
    return torch.stack(tensors).max(dim=0).values


def reduce_band(tensors):
    reduce_tensor = tensors[0].clone()
    if len(tensors) > 1:
        for t in tensors[1:]:
            reduce_tensor &= t
    return reduce_tensor


def reduce_bor(tensors):
    reduce_tensor = tensors[0].clone()
    if len(tensors) > 1:
        for t in tensors[1:]:
            reduce_tensor |= t
    return reduce_tensor


def reduce_bxor(tensors):
    reduce_tensor = tensors[0].clone()
    if len(tensors) > 1:
        for t in tensors[1:]:
            reduce_tensor ^= t
    return reduce_tensor


def mock_broadcast(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    if len(input_args) < 1 or len(input_kwargs) < 1:
        raise ValueError("input_args and input_kwargs should have at least 1 element")
    
    src = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.SRC)
    
    group = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.GROUP)
    group_ranks = group.get(DistributedCheckConst.GROUP_RANKS, [])
    if not group_ranks:
        raise ValueError("group_ranks should not be empty")
    real_src = src - min(group_ranks)
    if len(input_args) <= real_src:
        raise ValueError("input_args should have at least {} element".format(real_src + 1))
    
    return input_args[real_src][0]


def mock_reduce(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    if len(input_args) < 1 or len(input_kwargs) < 1:
        raise ValueError("input_args and input_kwargs should have at least 1 element")
    
    reduce_op = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.OP)
    tensors = []
    for arg in input_args:
        if len(arg) > 0:
            tensors.append(arg[0])
    reduce_tensor = None
    if not tensors:
        return reduce_tensor
    reduce_ops = {
        DistributedCheckConst.REDOPTYPE_SUM: reduce_sum,
        DistributedCheckConst.REDOPTYPE_PRODUCT: reduce_product,
        DistributedCheckConst.REDOPTYPE_MIN: reduce_min,
        DistributedCheckConst.REDOPTYPE_MAX: reduce_max,
        DistributedCheckConst.REDOPTYPE_BAND: reduce_band,
        DistributedCheckConst.REDOPTYPE_BOR: reduce_bor,
        DistributedCheckConst.REDOPTYPE_BXOR: reduce_bxor,
    }
    if reduce_op not in reduce_ops:
        raise ValueError(f"Unsupported reduce operation: {reduce_op}")
    reduce_tensor = reduce_ops[reduce_op](tensors)

    return reduce_tensor


def mock_scatter(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    if len(input_args) < 1 or len(input_kwargs) < 1:
        raise ValueError("input_args and input_kwargs should have at least 1 element")
    
    src = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.SRC)
    group = get_distributed_args(api_name, input_args[0], input_kwargs[0], DistributedCheckConst.GROUP)
    group_ranks = group.get(DistributedCheckConst.GROUP_RANKS, [])
    if not group_ranks:
        raise ValueError("group_ranks should not be empty")
    real_src = src - min(group_ranks)
    if len(input_args) <= real_src:
        raise ValueError("input_args should have at least {} element".format(real_src + 1))
    scatter_list = get_distributed_args(api_name, input_args[real_src], input_kwargs[real_src], 
                                        DistributedCheckConst.SCATTER_LIST)
    return scatter_list


def mock_all_gather(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    gather_tensor = []
    for data in input_args:
        if len(data) > 1:
            gather_tensor.append(data[1])
    return gather_tensor


def mock_all_to_all(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    input_tensor_list = []
    for data in input_args:
        if len(data) >= 2:
            input_tensor_list.append(data[1])
    world_size = len(input_tensor_list)
    output_tensor_list = []
    for rank in range(world_size):
        output_chunk = []
        for data in input_tensor_list:
            if len(data) <= rank:
                raise ValueError("input_tensor_list should have at least {} element".format(rank + 1))
            output_chunk.append(data[rank])
        output_tensor_list.append(output_chunk)
    return output_tensor_list


def mock_all_to_all_single(api_name, input_args, input_kwargs):
    check_object_type(input_args, list)
    check_object_type(input_kwargs, list)
    input_tensor_list = []
    for data in input_args:
        if len(data) >= 2:
            input_tensor_list.append(data[1])
    if not input_tensor_list:
        return []
    input_tensor = torch.stack(input_tensor_list)
    output_tensor = input_tensor.t()
    output_tensor_list = [tensor.clone() for tensor in output_tensor]
    return output_tensor_list
