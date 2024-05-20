from functools import wraps
import torch
from torch.utils.hooks import BackwardHook
from calibrator.functional.scope import ModuleRangeScope
from calibrator.common.utils import Const

class ModuleProcesser:
    module_stack = []
    api_parent_node = ""
    module_node = {}
    current_module_name = ""

    def __init__(self, scope):
        if isinstance(scope, ModuleRangeScope):
            self.scope = scope
        else:
            self.scope = None
        BackwardHook.setup_input_hook = ModuleProcesser.clone_return_value(BackwardHook.setup_input_hook)
        BackwardHook.setup_output_hook = ModuleProcesser.clone_return_value(BackwardHook.setup_output_hook)

    @staticmethod
    def clone_return_value(func):
        @wraps(func)
        def clone_return_value_func(*args, **kwargs):
            result = func(*args, **kwargs)
            if isinstance(result, torch.Tensor):
                result = result.clone()
            elif isinstance(result, tuple):
                result = tuple(r.clone() for r in result)
            return result

        return clone_return_value_func

    def node_hook(self, name, **kwargs):
        name_template = name
        prefix = name_template.rsplit(Const.SEP, 2)[0]  # _下划线???

        def pre_hook(module, input, output=None):
            if self.module_stack:
                ModuleProcesser.module_node[prefix] = self.module_stack[-1]
            else:
                ModuleProcesser.module_node[prefix] = None

            ModuleProcesser.module_stack.append(prefix)
            if self.module_stack:
                ModuleProcesser.api_parent_node = self.module_stack[-1]
            if self.scope:
                self.scope.begin_module(prefix)

        def end_hook(module, input, output=None):
            if self.module_stack:
                ModuleProcesser.module_stack.pop()
            if self.module_stack:
                ModuleProcesser.api_parent_node = self.module_stack[-1]
            else:
                ModuleProcesser.api_parent_node = None
            if self.scope:
                self.scope.end_module(prefix)

        if "start" in name:
            return pre_hook
        else:
            return end_hook
