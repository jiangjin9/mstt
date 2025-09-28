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

from functools import partial

import torch

from msprobe.core.common.const import Const
from msprobe.core.common.decorator import recursion_depth_decorator
from msprobe.pytorch.common.log import logger


class IndexedIterator:
    def __init__(self, iterable):
        self.iter = iter(iterable)
        self.idx = 0

    def __iter__(self):
        return self

    def __next__(self):
        item = next(self.iter)
        result = (item, self.idx)
        self.idx += 1
        return result 
    

class HookContext:
    def __init__(self, module, is_input, hook_func):
        self.module = module
        self.is_input = is_input
        self.hook_func = hook_func


def tensor_needs_hook(tensor, need_check_leaf=False):
    needs_hook = isinstance(tensor, torch.Tensor) and tensor.requires_grad and torch.is_grad_enabled()
    if need_check_leaf:
        needs_hook &= tensor.grad_fn is not None
    return needs_hook


@recursion_depth_decorator("Dump: wrap_setup_backward_hook.parse_tensor", max_depth=Const.DUMP_MAX_DEPTH)
def parse_tensor(item, tensor_list):
    if tensor_needs_hook(item):
        tensor_list.append(item)
    elif isinstance(item, (list, tuple)):
        for value in item:
            parse_tensor(value, tensor_list)
    elif isinstance(item, dict):
        for value in item.values():
            parse_tensor(value, tensor_list)


@recursion_depth_decorator("Dump: wrap_setup_backward_hook.rebuild_args", max_depth=Const.DUMP_MAX_DEPTH)
def rebuild_args(item, tensor_iter, ctx, need_check_leaf=False):
    if tensor_needs_hook(item, need_check_leaf):
        arg, index = next(tensor_iter)
        if ctx.is_input:
            arg = arg.expand_as(arg)
            arg.grad_fn.register_hook(
                partial(ctx.hook_func(index, grad_index=0), ctx.module)
            )
            return arg
        else:
            grad_index = arg.expand_as(arg).grad_fn.next_functions[0][1]
            arg.grad_fn.register_hook(
                partial(ctx.hook_func(index, grad_index=grad_index), ctx.module)
            )
            return arg
    if isinstance(item, list):
        for index, value in enumerate(item):
            item[index] = rebuild_args(value, tensor_iter, ctx, need_check_leaf=True)
        return item
    if isinstance(item, dict):
        for key, value in item.items():
            item[key] = rebuild_args(value, tensor_iter, ctx, need_check_leaf=True)
        return item
    if isinstance(item, tuple):
        if hasattr(item, '_fields'):
            return type(item)(*[rebuild_args(i, tensor_iter, ctx) for i in item])
        return type(item)([rebuild_args(i, tensor_iter, ctx) for i in item])
    return item


def wrap_setup_hook_func(args, func, is_input, module):
    tensor_list = []
    parse_tensor(args, tensor_list)
    tensor_iter = IndexedIterator(tensor_list)
    ctx = HookContext(func, is_input, module)
    try:
        new_data = rebuild_args(args, tensor_iter, ctx)
    except Exception as e:
        logger.debug(f"Unsupported data in setup input/output hook. The detail info: {e}")
        new_data = args

    return new_data

