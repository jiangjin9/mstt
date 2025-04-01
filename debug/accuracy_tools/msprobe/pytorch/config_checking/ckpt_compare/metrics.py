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

import torch
from torch.nn import functional as F

from msprobe.pytorch.common.log import logger

MAX_SLICE = 1000000


def in_different_shape(a, b):
    if a.shape != b.shape:
        logger.warning(f"a, b are in different shape. a: {a.shape}, b: {b.shape}")
        return True
    return False


def l2_distance(a, b):
    if a is None or b is None:
        return None
    if in_different_shape(a, b):
        return None
    return (a - b).square().sum().sqrt().item()


def cos_sim(a, b, eps=1e-8):
    if a is None or b is None:
        return None
    if a.dtype not in [torch.float64, torch.float32, torch.float16, torch.bfloat16]:
        return None

    if in_different_shape(a, b):
        return None
    if a.dim() > 0:
        a = a.flatten().squeeze()
        b = b.flatten().squeeze()

    num_element = a.numel()
    if num_element > MAX_SLICE:
        logger.info(f'num parameters: {num_element}. Calculate cos by chunks')
        n_batch = num_element // MAX_SLICE + 1
        sim = 0
        total_norm_a = eps
        total_norm_b = eps
        for i in range(n_batch):
            slice_a = a[i * MAX_SLICE: min((i + 1) * MAX_SLICE, num_element)]
            slice_b = b[i * MAX_SLICE: min((i + 1) * MAX_SLICE, num_element)]
            slice_sim = (slice_a * slice_b).sum().item()
            total_norm_a += (slice_a ** 2).sum().item()
            total_norm_b += (slice_a ** 2).sum().item()
            sim += slice_sim
        sim = sim / total_norm_a ** 0.5 / total_norm_b ** 0.5

    else:
        sim = F.cosine_similarity(a, b, dim=0, eps=eps).item()

    return sim


def numel(a, b):
    n1 = a.numel()
    n2 = b.numel()
    if n1 != n2:
        logger.warning('parameters have different number of element')
        return (n1, n2)
    return n1


def shape(a, b):
    s1 = a.shape
    s2 = b.shape
    if in_different_shape(a, b):
        return [list(s1), list(s2)]
    return list(s1)


METRIC_FUNC = {
    'l2': l2_distance, 
    'cos': cos_sim, 
    'numel': numel, 
    'shape': shape
    }