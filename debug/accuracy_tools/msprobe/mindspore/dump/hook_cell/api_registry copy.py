# Copyright 2024 Huawei Technologies Co., Ltd
#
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
# ============================================================================

import os
import functools
import mindspore as ms
from mindspore import ops
from mindspore.common.tensor import Tensor
from msprobe.core.common.utils import Const
from msprobe.core.data_dump.data_processor.base import ModuleBackwardInputsOutputs, ModuleForwardInputsOutputs
from msprobe.mindspore.dump.hook_cell.wrap_functional import get_functional_ops, setup_hooks, \
    HOOKFunctionalOP, HOOKMintOP, HOOKMintNNFunctionalOP
from msprobe.mindspore.dump.hook_cell.wrap_tensor import get_tensor_ops, wrap_tensor_ops_and_bind, HOOKTensor
from msprobe.core.common.utils import Const

PRIMITIVE_PREFIX = "Primitive"

class ApiRegistry:
    def __init__(self):
        self.tensor_ori_attr = {}
        self.functional_ori_attr = {}
        self.mint_ops_ori_attr = {}
        self.mint_func_ops_ori_attr = {}
        self.norm_inner_ops_ori_attr = {}

        self.tensor_hook_attr = {}
        self.functional_hook_attr = {}
        self.mint_ops_hook_attr = {}
        self.mint_func_ops_hook_attr = {}
        self.norm_inner_ops_hook_attr = {}

        self.norm_inner_ops = ["norm", "square", "sqrt", "is_complex"]
        self.primitive_counters = {}

    @staticmethod
    def store_ori_attr(ori_api_group, api_list, api_ori_attr):
        for api in api_list:
            if Const.SEP in api:
                sub_module_name, sub_op = api.rsplit(Const.SEP, 1)
                sub_module = getattr(ori_api_group, sub_module_name)
                api_ori_attr[api] = getattr(sub_module, sub_op)
            else:
                api_ori_attr[api] = getattr(ori_api_group, api)

    @staticmethod
    def set_api_attr(api_group, attr_dict):
        for api, api_attr in attr_dict.items():
            if Const.SEP in api:
                sub_module_name, sub_op = api.rsplit(Const.SEP, 1)
                sub_module = getattr(api_group, sub_module_name, None)
                if sub_module is not None:
                    setattr(sub_module, sub_op, api_attr)
            else:
                setattr(api_group, api, api_attr)

    def norm_inner_op_set_hook_func(self):
        self.set_api_attr(ms.ops, self.norm_inner_ops_hook_attr)

    def norm_inner_op_set_ori_func(self):
        self.set_api_attr(ms.ops, self.norm_inner_ops_ori_attr)

    def api_set_hook_func(self):
        self.set_api_attr(ms.Tensor, self.tensor_hook_attr)
        self.set_api_attr(ms.ops, self.functional_hook_attr)
        self.set_api_attr(ms.mint, self.mint_ops_hook_attr)
        self.set_api_attr(ms.mint.nn.functional, self.mint_func_ops_hook_attr)

    def api_set_ori_func(self):
        self.set_api_attr(ms.Tensor, self.tensor_ori_attr)
        self.set_api_attr(ms.ops, self.functional_ori_attr)
        self.set_api_attr(ms.mint, self.mint_ops_ori_attr)
        self.set_api_attr(ms.mint.nn.functional, self.mint_func_ops_ori_attr)

    def initialize_hook(self, hook):
        self.store_ori_attr(ms.Tensor, get_tensor_ops(), self.tensor_ori_attr)
        wrap_tensor_ops_and_bind(hook)
        for attr_name in dir(HOOKTensor):
            if attr_name.startswith(Const.ATTR_NAME_PREFIX):
                self.tensor_hook_attr[attr_name[Const.ATTR_NAME_PREFIX_LEN:]] = getattr(HOOKTensor, attr_name)

        functional_ops, mint_ops, mint_func_ops = get_functional_ops()
        self.store_ori_attr(ms.ops, self.norm_inner_ops, self.norm_inner_ops_ori_attr)
        self.store_ori_attr(ms.ops, functional_ops, self.functional_ori_attr)
        self.store_ori_attr(ms.mint, mint_ops, self.mint_ops_ori_attr)
        self.store_ori_attr(ms.mint.nn.functional, mint_func_ops, self.mint_func_ops_ori_attr)
        setup_hooks(hook)
        for attr_name in dir(HOOKFunctionalOP):
            if attr_name.startswith(Const.ATTR_NAME_PREFIX):
                self.functional_hook_attr[attr_name[Const.ATTR_NAME_PREFIX_LEN:]] = getattr(HOOKFunctionalOP, attr_name)
                if attr_name[Const.ATTR_NAME_PREFIX_LEN:] in self.norm_inner_ops:
                    self.norm_inner_ops_hook_attr[attr_name[Const.ATTR_NAME_PREFIX_LEN:]] = getattr(HOOKFunctionalOP, attr_name)
        for attr_name in dir(HOOKMintOP):
            if attr_name.startswith(Const.ATTR_NAME_PREFIX):
                self.mint_ops_hook_attr[attr_name[Const.ATTR_NAME_PREFIX_LEN:]] = getattr(HOOKMintOP, attr_name)
        for attr_name in dir(HOOKMintNNFunctionalOP):
            if attr_name.startswith(Const.ATTR_NAME_PREFIX):
                self.mint_func_ops_hook_attr[attr_name[Const.ATTR_NAME_PREFIX_LEN:]] = getattr(HOOKMintNNFunctionalOP, attr_name)    

    def wrap_primitive(self, origin_func, primitive_name, service_instance):
        primitive_instance = self
        def func(self, *args, **kwargs):
            if primitive_name not in primitive_instance.primitive_counters:
                primitive_instance.primitive_counters[primitive_name] = 0
            else:
                primitive_instance.primitive_counters[primitive_name] += 1

            current_count = primitive_instance.primitive_counters[primitive_name]
            updated_primitive_name = f"{PRIMITIVE_PREFIX}.{primitive_name}.{current_count}"
            captured_grads_input = []
            captured_grads_output = []

            def input_backward_hook(grad):
                print(f"Grad input length: {len(grad)}")
                print("Captured input grad:", grad)
                captured_grads_input.append(grad)
                backward_primitive_name = updated_primitive_name + Const.BACKWARD
                new_module_input_output = ModuleBackwardInputsOutputs(
                    grad_input=tuple(captured_grads_input),
                    grad_output=tuple(captured_grads_output) if captured_grads_output else None
                )
                service_instance.data_collector.backward_data_collect(
                    backward_primitive_name + Const.BACKWARD, self, os.getpid(), new_module_input_output
                )
#1未考虑多输出场景
# 如果时多grad呢
# 3 输出的序号问题
            def output_backward_hook(grad):
                captured_grads_output.append(grad)
                backward_primitive_name = f"{updated_primitive_name}.{Const.BACKWARD}"
                new_module_input_output = ModuleBackwardInputsOutputs(
                    grad_input=None,
                    grad_output=tuple(captured_grads_output)
                )
                service_instance.data_collector.backward_data_collect(
                    backward_primitive_name + Const.BACKWARD, self, os.getpid(), new_module_input_output
                )

            if not service_instance.switch:
                return origin_func(*args, **kwargs)

            print(f"Entering {updated_primitive_name} hook, number of args: {len(args)}, name: {self.name}")
            hooked_inputs = []

            # for idx, arg in enumerate(args):
            #     if isinstance(arg, Tensor):
            #         arg_hooked = ops.HookBackward(input_backward_hook)(arg)
            #         hooked_inputs.append(arg_hooked)
            #     else:
            #         hooked_inputs.append(arg)

            out = origin_func(*args, **kwargs)
            forward_primitive_name = f"{updated_primitive_name}.{Const.FORWARD}"

            if service_instance.data_collector:
                module_input_output = ModuleForwardInputsOutputs(args=args, kwargs=kwargs, output=out)
                service_instance.data_collector.forward_data_collect(forward_primitive_name, self, os.getpid(), module_input_output)
                if service_instance.data_collector.if_return_forward_new_output():
                    out = service_instance.data_collector.get_forward_new_output()

            if isinstance(out, Tensor):
                out = ops.HookBackward(output_backward_hook)(out)
            elif isinstance(out, tuple):
                hooked_outputs = []
                for tensor in out:
                    if isinstance(tensor, Tensor):
                        hooked_outputs.append(ops.HookBackward(output_backward_hook)(tensor))
                    else:
                        hooked_outputs.append(tensor)
                out = tuple(hooked_outputs)

            return out

        return func

    def register_hooks(self, service_instance):
        primitive_set = set()
        for name, cell in service_instance.model.cells_and_names():
            for pname, primitive in cell._primitives.items():
                primitive_set.add((pname, primitive))

        for pname, primitive in primitive_set:
            print("primitive name is", pname)
            NewPrimitive = type('NewPrimitive', (primitive.__class__,), {'__call__': self.wrap_primitive(primitive.__call__, pname, service_instance)})
            primitive.__class__ = NewPrimitive

api_register = ApiRegistry()
