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

from msprobe.core.common.const import DistributedCheckConst


def mock_broadcast(input_args, input_kwargs):
    
    src = input_args[0][1]
    group = input_kwargs[0].get(DistributedCheckConst.GROUP)
    group_ranks = group.get(DistributedCheckConst.GROUP_RANKS)
    real_src = src - min(group_ranks)
    
    return input_args[real_src][0]


