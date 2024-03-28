#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2019-2020. Huawei Technologies Co., Ltd. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License");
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
"""

import os

import torch
import yaml

from .hook_module import HOOKModule
from ..common.utils import torch_device_guard


cur_path = os.path.dirname(os.path.realpath(__file__))
yaml_path = os.path.join(cur_path, "support_wrap_ops.yaml")
with open(yaml_path, 'r') as f:
    WrapLinalgOps = yaml.safe_load(f).get('torch.linalg', [])


def get_linalg_ops():
    global WrapLinalgOps
    return WrapLinalgOps


LinalgOps = {op: getattr(torch.linalg, op) for op in get_linalg_ops()}


class HOOKLinalgOP(object):
    pass


class LinalgOPTemplate(HOOKModule):

    def __init__(self, op_name, hook):
        self.op_name_ = op_name
        self.prefix_op_name_ = "Linalg_" + str(op_name) + "_"
        super().__init__(hook)

    @torch_device_guard
    def forward(self, *args, **kwargs):
        return LinalgOps[self.op_name_](*args, **kwargs)


def wrap_linalg_op(op_name, hook):

    def linalg_op_template(*args, **kwargs):
        return LinalgOPTemplate(op_name, hook)(*args, **kwargs)

    return linalg_op_template


def wrap_linalg_ops_and_bind(hook):
    _linalg_ops = get_linalg_ops()
    for op_name in _linalg_ops:
        setattr(HOOKLinalgOP, "wrap_" + op_name, wrap_linalg_op(op_name, hook))