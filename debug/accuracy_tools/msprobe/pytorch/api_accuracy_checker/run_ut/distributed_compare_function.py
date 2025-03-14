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

from msprobe.core.common.const import CompareConst


def compare_broadcast(device_out, bench_out, **kwargs):
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    compare_result = torch.equal(device_out[0].cpu(), bench_out)

    return CompareConst.PASS if compare_result else CompareConst.ERROR


def compare_all_reduce(device_out, bench_out, **kwargs):
    if len(device_out) < 1:
        raise ValueError("device_out should not be empty")
    compare_result = torch.equal(device_out[0].cpu(), bench_out)

    return CompareConst.PASS if compare_result else CompareConst.ERROR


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
