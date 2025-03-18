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

import itertools
import torch
import tqdm

from msprobe.core.common.const import CompareConst, DistributedCheckConst


def cumulative_check(rank, inputs, output, min_bound, max_bound):
    # 检查每个元素是否在最小值和最大值之间
    res = CompareConst.PASS
    out_of_bounds = torch.nonzero((output < min_bound) | (output > max_bound))
    if out_of_bounds.shape[0] == 0:
        return res
    # 对超出范围的值进行累加序遍历检查
    perms = list(itertools.permutations(list(range(len(inputs)))))
    if len(out_of_bounds) > DistributedCheckConst.MAX_CUMSUM_CHECK_NUM:
        res = CompareConst.WARNING
        out_of_bounds = out_of_bounds[: DistributedCheckConst.MAX_CUMSUM_CHECK_NUM]
    pbar = tqdm.tqdm(
        out_of_bounds,
        position=rank + 1,
        desc=f"Suspicious cumulative result check for rank{rank}",
    )
    for indice in pbar:
        indice_tuple = tuple(indice)
        input_values = torch.stack([input_[indice_tuple] for input_ in inputs])[perms]
        for i in range(1, len(inputs)):
            input_values[:, 0] += input_values[:, i]
        if output[indice_tuple] not in input_values[:, 0]:
            res = CompareConst.ERROR
            break
    pbar.close()
    return res
    

def compare_broadcast(device_out, bench_out, **kwargs):
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    compare_result = torch.equal(device_out[0].cpu(), bench_out)

    return CompareConst.PASS if compare_result else CompareConst.ERROR


def compare_all_reduce(device_out, bench_out, **kwargs):
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    if isinstance(bench_out, tuple):
        rank = kwargs.get("local_rank", 0)
        input_args = kwargs.get("input_args", [])
        tensors = []
        for arg in input_args:
            if len(arg) > 0:
                tensors.append(arg[0])
        if len(tensors) < 1:
            raise ValueError("input_args should have at least 1 element")
        result = cumulative_check(rank, tensors, device_out[0].cpu(), *bench_out)
    else:
        compare_result = torch.equal(device_out[0].cpu(), bench_out)
        result = CompareConst.PASS if compare_result else CompareConst.ERROR
    return result


def compare_scatter(device_out, bench_out, **kwargs):
    rank = kwargs.get("local_rank", 0)
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    if len(bench_out) <= rank:
        raise ValueError("bench_out should have at least rank+1 outputs")
    compare_result = torch.equal(device_out[0].cpu(), bench_out[rank])

    return CompareConst.PASS if compare_result else CompareConst.ERROR


def compare_all_gather(device_out, bench_out, **kwargs):
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    device_out_cpu = [tensor.cpu() for tensor in device_out[0]]
    compare_result = all(torch.equal(a, b) for a, b in zip(device_out_cpu, bench_out))

    return CompareConst.PASS if compare_result else CompareConst.ERROR


def compare_all_to_all(device_out, bench_out, **kwargs):
    rank = kwargs.get("local_rank", 0)
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    device_out_cpu = [tensor.cpu() for tensor in device_out[0]]
    compare_result = all(torch.equal(a, b) for a, b in zip(device_out_cpu, bench_out[rank]))

    return CompareConst.PASS if compare_result else CompareConst.ERROR


def compare_all_to_all_single(device_out, bench_out, **kwargs):
    rank = kwargs.get("local_rank", 0)
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    compare_result = torch.equal(device_out[0].cpu(), bench_out[rank])

    return CompareConst.PASS if compare_result else CompareConst.ERROR
