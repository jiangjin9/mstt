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
import types
import torch

from tinker.model.block_adapter import BlockAdapter
from tinker.model.block_infos import BlockInfo


class ObservationBlock(torch.nn.Module):
    def __init__(self, block_adapter: BlockAdapter):
        super().__init__()
        self.block_adapter = block_adapter
        self.name = self.block_adapter.name
        # for profiling
        self.weight_size = 0
        # 提取block_adapter中属性，以及特定方法和module到self中
        self.extract_init_attr(self.block_adapter.module)
        self.block_adapter.copy_method_module(self)
        self.copy_func_module(self.block_adapter)
        weight_module = self.block_adapter.weight_module()
        if not isinstance(weight_module, tuple):
            weight_module = (weight_module,)
        self.set_weight_size(*weight_module)

    def extract_init_attr(self, module):
        """为了复用前向代码 将所有非module属性拿过来"""
        for attr in module.__dict__:
            if not attr.startswith('_') and not isinstance(attr, torch.nn.Module):
                setattr(self, attr, getattr(module, attr))

    def set_weight_size(self, *modules):
        """根据入参Module 自动计算权重参数含量"""
        for module in modules:
            self.weight_size += sum(p.numel() for p in module.parameters() if p.requires_grad)

    def forward(self, input_tensors):
        outputs = self.block_adapter.origin_forward(self, **input_tensors)
        if not isinstance(outputs, tuple):
            outputs = (outputs,)
        return {k: v for k, v in zip(self.block_adapter.output_name, outputs)}

    def copy_func_module(self, block_adapter):
        for k, _ in block_adapter.__class__.__dict__.items():
            if k.startswith('_'):
                continue
            func = getattr(block_adapter, k, None)
            if not isinstance(func, types.FunctionType):
                continue
            setattr(self, k, func)


def gen_block(block_info: BlockInfo):
    """基于block_info,给出模型实例"""
    if block_info.block_adapter is not None:
        return ObservationBlock(block_info.block_adapter(block_info.name, block_info.module))
    else:
        raise RuntimeError(f"operator {block_info.name} is not supported.")
