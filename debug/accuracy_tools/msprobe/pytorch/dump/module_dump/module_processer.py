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

from functools import wraps

import torch
from torch.utils.hooks import BackwardHook

from msprobe.core.common.const import Const
from msprobe.core.common.utils import recursion_depth_decorator
from msprobe.core.data_dump.scope import BaseScope, ModuleRangeScope, MixRangeScope
from msprobe.pytorch.common.log import logger
from msprobe.pytorch.common.utils import replace_last_occurrence, is_float8_tensor

torch_version_above_or_equal_2 = torch.__version__.split('+')[0] >= '2.0'
if torch_version_above_or_equal_2:
    from torch.utils.checkpoint import checkpoint as origin_checkpoint, set_checkpoint_early_stop


def checkpoint_without_early_stop(*args, **kwargs):
    with set_checkpoint_early_stop(False):
        return origin_checkpoint(*args, **kwargs)


def replace_checkpoint():
    if torch_version_above_or_equal_2:
        torch.utils.checkpoint.checkpoint = checkpoint_without_early_stop


class ModuleProcesser:
    module_count = {}
    module_stack = []
    module_node = {}
    module_bw_hook_kernels = {}
    module_with_backward_hook = {}

    def __init__(self, scope):
        self.scope = scope if isinstance(scope, (ModuleRangeScope, MixRangeScope)) else None
        BackwardHook.setup_input_hook = ModuleProcesser.clone_return_value(BackwardHook.setup_input_hook)
        BackwardHook.setup_output_hook = ModuleProcesser.clone_return_value(BackwardHook.setup_output_hook)
        replace_checkpoint()

    @staticmethod
    def clone_return_value(func):
        @wraps(func)
        def clone_return_value_func(*args, **kwargs):
            result = func(*args, **kwargs)
            return ModuleProcesser.clone_if_tensor(result)

        return clone_return_value_func

    @staticmethod
    @recursion_depth_decorator("ModuleDump: ModuleProcesser.clone_if_tensor", max_depth=Const.DUMP_MAX_DEPTH)
    def clone_if_tensor(result):
        if isinstance(result, torch.Tensor) and not is_float8_tensor(result):
            return result.clone()
        elif type(result) is tuple:
            return tuple(ModuleProcesser.clone_if_tensor(x) for x in result)
        elif type(result) is list:
            return list(ModuleProcesser.clone_if_tensor(x) for x in result)
        elif type(result) is dict:
            return {k: ModuleProcesser.clone_if_tensor(v) for k, v in result.items()}
        else:
            return result

    @staticmethod
    def set_and_get_calls_number(module_name):
        if module_name not in ModuleProcesser.module_count:
            ModuleProcesser.module_count[module_name] = 0
        else:
            ModuleProcesser.module_count[module_name] += 1
        return ModuleProcesser.module_count[module_name]

    @staticmethod
    def has_register_backward_hook(module):
        return hasattr(module, '_backward_hooks') and \
            len(module._backward_hooks) > 0 and \
            module._is_full_backward_hook is False

    @staticmethod
    def get_modules_and_names(models):
        modules_and_names_with_index = {}
        if isinstance(models, (list, tuple)):
            for index, model in enumerate(models):
                modules_and_names_with_index[str(index)] = model.named_modules()
        else:
            modules_and_names_with_index["-1"] = models.named_modules()
        return modules_and_names_with_index

    @classmethod
    def reset_module_stats(cls):
        cls.module_count = {}
        cls.module_stack = []
        cls.module_node = {}

    def register_module_hook(self, models, build_hook):
        logger.info_on_rank_0("The init dump is enabled, and the module dump function will not be available.")
        modules_and_names_with_index = self.get_modules_and_names(models)
        for index, modules_and_names in modules_and_names_with_index.items():
            model = models if index == "-1" else models[int(index)]
            for name, module in modules_and_names:
                if module == model:
                    continue
                if module.__class__.__name__ == "FullyShardedDataParallel":
                    continue

                module_index = (index + Const.SEP) if index != "-1" else ""
                prefix_name = (BaseScope.Module_Type_Module + Const.SEP + module_index +
                               name + Const.SEP + module.__class__.__name__ + Const.SEP)

                forward_pre_hook, forward_hook = self.build_module_hook(prefix_name, build_hook)

                if self.has_register_backward_hook(module):
                    logger.warning(
                        f"The {prefix_name[:-1]} has registered deprecated register_backward_hook,"
                        f"which may cause abnormal data dump. The backward data dump for this module will be skipped."
                    )
                    ModuleProcesser.module_with_backward_hook[prefix_name] = True
                module.register_forward_pre_hook(forward_pre_hook)
                if torch_version_above_or_equal_2:
                    module.register_forward_hook(forward_hook, with_kwargs=True)
                else:
                    module.register_forward_hook(forward_hook)

    def build_module_hook(self, module_name, build_data_hook):
        def forward_pre_hook(module, args, kwargs=None):
            forward_name_prefix = module_name + Const.FORWARD
            backward_name_prefix = module_name + Const.BACKWARD
            index = ModuleProcesser.set_and_get_calls_number(module_name)
            full_forward_name = forward_name_prefix + Const.SEP + str(index)
            full_backward_name = backward_name_prefix + Const.SEP + str(index)

            self.set_construct_info(full_forward_name, 'begin', Const.FORWARD)

            _, _, backward_data_hook = build_data_hook(BaseScope.Module_Type_Module, full_forward_name)

            def get_backward_pre_hook(full_backward_name):
                def backward_pre_hook_fn(module, grad_output):
                    self.set_construct_info(full_backward_name, 'begin', Const.BACKWARD)
                return backward_pre_hook_fn

            def get_backward_hook(backward_data_hook, full_backward_name):
                def backward_hook_fn(module, grad_input, grad_output):
                    self.set_construct_info(full_backward_name, 'end', Const.BACKWARD)
                    return backward_data_hook(module, grad_input, grad_output)
                return backward_hook_fn

            if not ModuleProcesser.module_with_backward_hook.get(module_name):
                backward_pre_hook = get_backward_pre_hook(full_backward_name)
                backward_hook = get_backward_hook(backward_data_hook, full_backward_name)
                if torch_version_above_or_equal_2:
                    bw_hook = BackwardHook(module, [backward_hook], [backward_pre_hook])
                else:
                    bw_hook = BackwardHook(module, [backward_hook])
                ModuleProcesser.module_bw_hook_kernels[full_forward_name] = bw_hook
                args = bw_hook.setup_input_hook(args)
            return args

        def forward_hook(module, args, kwargs_or_output, output_or_kwargs=None):
            name_prefix = module_name + Const.FORWARD
            index = ModuleProcesser.module_count.get(module_name)
            full_name = name_prefix + Const.SEP + str(index)

            self.set_construct_info(full_name, 'end', Const.FORWARD)

            _, forward_data_hook, _ = build_data_hook(BaseScope.Module_Type_Module, full_name)
            hook_result = forward_data_hook(module, args, kwargs_or_output, output_or_kwargs)
            result = hook_result

            bw_hook = ModuleProcesser.module_bw_hook_kernels.get(full_name)
            if bw_hook:
                if not isinstance(result, (torch.Tensor, tuple)):
                    logger.warning("For backward hooks to be called,"
                                   " module output should be a Tensor or a tuple of Tensors"
                                   f" but received {type(result)}")
                result = bw_hook.setup_output_hook(result)

            return result

        return forward_pre_hook, forward_hook

    def set_construct_info(self, full_name, begin_or_end, forward_or_backward):
        if begin_or_end == 'begin':
            if self.module_stack:
                ModuleProcesser.module_node[full_name] = self.module_stack[-1]
            else:
                ModuleProcesser.module_node[full_name] = None
            ModuleProcesser.module_stack.append(full_name)
            if self.scope:
                self.scope.begin_module(full_name)
        else:
            if not torch_version_above_or_equal_2 and forward_or_backward == Const.BACKWARD:
                if self.scope:
                    self.scope.begin_module(full_name)
            else:
                if self.module_stack:
                    ModuleProcesser.module_stack.pop()
                if self.scope:
                    self.scope.end_module(full_name)
