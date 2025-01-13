# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
# All rights reserved.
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

import os

from mindspore import ops
from mindspore.common.tensor import Tensor
from mindspore.ops import Primitive

from msprobe.core.common.utils import Const, DumpException
from msprobe.core.data_dump.data_processor.base import (ModuleBackwardInputs, ModuleBackwardOutputs,
                                                        ModuleForwardInputsOutputs)
from msprobe.mindspore.common.log import logger


def find_primitives(nn_model, primitives_set, visited=None):
    """
    递归遍历模块，查找所有 Primitive 的实例，并将其名称和实例添加到 primitives_set 中。

    :param module: 需要遍历的 MindSpore 模块
    :param primitives_set: 用于存储 (pname, instance) 的集合
    :param visited: 用于跟踪已访问模块的集合
    """
    # if visited is None:
    #     visited = set()

    print("=== Debugging: find_primitives 被调用 ===")
    print("module:", nn_model)
    print("module 类型:", type(nn_model))
    print("===================================")

    # if id(nn_model) in visited:
    #     print(f"已访问模块: {prefix if prefix else 'root'}，跳过")
    #     return
    # visited.add(id(nn_model))

    print(f"正在遍历模块类型: {type(nn_model)}")

    # 遍历 cells_and_names()
    # for name, sub_module in nn_model.cells_and_names():
    #     named_modules
    # for name, sub_module in nn_model.named_modules():

    # 遍历所有其他属性，检查是否为 Primitive 实例
    print(f"遍历子模块: {nn_model}, 类型: {type(nn_model)}")
    for attr_name, attr_value in vars(nn_model).items():
        print(f"检查属性: {attr_name}, 类型: {type(attr_value)}")
        # if attr_name.startswith('_'):
        #     continue  # 跳过私有和特殊属性
        full_attr_name = f"{prefix}.{attr_name}" if prefix else attr_name
        print(f"完整属性名: {full_attr_name}")  # 打印完整的属性名称

        if isinstance(attr_value, Primitive):
            if (full_attr_name, attr_value) not in primitives_set:
                primitives_set.add((attr_name, attr_value))
                print(f"找到 Primitive (属性): {full_attr_name}, 实例: {attr_value}")
            else:
                print(f"Primitive 已存在于集合中: {full_attr_name}")  # 打印已存在的 Primitive
        else:
            print(f"属性 {full_attr_name} 不是 Primitive 类型")  # 打印属性不是 Primitive 类型的提示
        print("-" * 50)  # 分隔线，便于阅读输出


class PrimitiveHookService:
    def __init__(self, service_instance):
        self.primitive_counters = {}
        self.service_instance = service_instance

    def wrap_primitive(self, origin_func, primitive_name):
        """
        包装原始的 primitive 函数，添加输入和输出的 hook 以捕获前向和反向数据。

        Args:
            origin_func (callable): 原始 的 primitive 函数。
            primitive_name (str): 原始的 primitive 名称。

        Returns:
            callable: 包装后的 primitive 函数。
        """

        def create_backward_hook(captured_grads, num_tensors, updated_primitive_name, hook_type):
            """
            创建反向 hook 函数，用于捕获梯度。

            Args:
                captured_grads (list): 用于保存捕获的梯度。
                num_tensors (int): 张量数量。
                updated_primitive_name (str): 更新后的 primitive 名称。
                hook_type (str): hook 类型 (输入/输出)。

            Returns:
                callable: 反向 hook 函数。
            """

            def backward_hook(grad):
                captured_grads.extend(grad)
                backward_primitive_name = f"{updated_primitive_name}{Const.SEP}{Const.BACKWARD}"
                if self.service_instance.inner_switch:
                    return
                self.service_instance.inner_switch = True
                try:
                    if hook_type == Const.INPUT:
                        self.service_instance.data_collector.update_api_or_module_name(backward_primitive_name)
                        new_module_input_output = ModuleBackwardOutputs(grad_output=tuple(captured_grads))
                        self.service_instance.data_collector.backward_output_data_collect(
                            backward_primitive_name, self, os.getpid(), new_module_input_output
                        )
                    elif hook_type == Const.OUTPUT:
                        self.service_instance.data_collector.update_api_or_module_name(backward_primitive_name)
                        new_module_input_output = ModuleBackwardInputs(grad_input=tuple(captured_grads))
                        self.service_instance.data_collector.backward_input_data_collect(
                            backward_primitive_name, self, os.getpid(), new_module_input_output
                        )

                except Exception as exception:
                    logger.error(f"This is a primitive op {hook_type}_backward dump error: {exception}, "
                                 f"updated_primitive_name: {updated_primitive_name}")
                    raise DumpException(DumpException.BACKWARD_DATA_COLLECTION_ERROR) from exception
                self.service_instance.inner_switch = False

            return backward_hook

        def hook_primitive_inputs(args, captured_grads_input, updated_primitive_name):
            """
            针对前向输入添加 hook。

            Args:
                args (tuple): primitive 输入参数。
                captured_grads_input (list): 捕获的输入梯度。
                updated_primitive_name (str): 更新后的 primitive 名称。

            Returns:
                list: 添加了 hook 的输入。
            """
            hooked_inputs = []
            num_tensors = sum(isinstance(arg, Tensor) for arg in args)
            input_backward_hook = create_backward_hook(captured_grads_input, num_tensors, updated_primitive_name,
                                                       Const.INPUT)
            print(f"[hook_primitive_inputs] (args) 类型: {type((args))}")
            for idx, arg in enumerate(args):
                if isinstance(arg, Tensor):
                    # print(f"[hook_primitive_inputs] arg: {arg}")
                    print(f"[hook_primitive_inputs] arg 类型: {type(arg)}")
                    print(f"[hook_primitive_inputs] 为第 {idx} 个 Tensor 输入添加 hook。")
                    # arg_hooked = ops.HookBackward(input_backward_hook)(arg)
                    arg_hooked = arg.register_hook(input_backward_hook)
                    hooked_inputs.append(arg)
                    print(f"[hook_primitive_inputs] Tensor 输入 {idx} 已添加 hook。")
                    # print(f"[hook_primitive_inputs] arg_hooked: {arg_hooked}")
                    print(f"[hook_primitive_inputs] arg_hooked 类型: {type(arg_hooked)}")
                else:
                    print(f"[hook_primitive_inputs] 第 {idx} 个输入不是 Tensor，跳过 hook。")
                    hooked_inputs.append(arg)
            return tuple(hooked_inputs)

        def hook_primitive_outputs(out, captured_grads_output, updated_primitive_name):
            """
            针对前向输出添加 hook。

            Args:
                out (Tensor/tuple): primitive 输出。
                captured_grads_output (list): 捕获的输出梯度。
                updated_primitive_name (str): 更新后的 primitive 名称。

            Returns:
                Tensor/tuple: 添加了 hook 的输出。
            """
            if isinstance(out, tuple):
                num_output_tensors = sum(isinstance(tensor, Tensor) for tensor in out)
            else:
                num_output_tensors = 1
            output_backward_hook = create_backward_hook(captured_grads_output, num_output_tensors,
                                                        updated_primitive_name, Const.OUTPUT)

            if isinstance(out, Tensor):
                out.register_hook(output_backward_hook)
                return out
            elif isinstance(out, tuple):
                hooked_outputs = []
                for tensor in out:
                    if isinstance(tensor, Tensor):
                        tensor.register_hook(output_backward_hook)
                        hooked_outputs.append(tensor)
                    else:
                        hooked_outputs.append(tensor)
                return tuple(hooked_outputs)
            return out

        def pre_forward_hook(primitive_name, primitive_instance, args, kwargs):
            module_input_output = ModuleForwardInputsOutputs(args=args, kwargs=kwargs, output=None)
            if self.service_instance.inner_switch:
                return
            self.service_instance.inner_switch = True
            try:
                self.service_instance.data_collector.forward_input_data_collect(
                    primitive_name,
                    primitive_instance,
                    os.getpid(),
                    module_input_output
                )
            except Exception as exception:
                logger.error(f"This is a primitive op dump error during forward input data collection: {exception}, "
                             f"primitive_name: {primitive_name}")
                raise DumpException(DumpException.FORWARD_DATA_COLLECTION_ERROR) from exception
            self.service_instance.inner_switch = False

        def post_forward_hook(primitive_name, primitive_instance, args, kwargs, output):
            module_input_output = ModuleForwardInputsOutputs(args=args, kwargs=kwargs, output=output)
            if self.service_instance.inner_switch:
                return
            self.service_instance.inner_switch = True
            try:
                self.service_instance.data_collector.forward_output_data_collect(
                    primitive_name,
                    primitive_instance,
                    os.getpid(),
                    module_input_output
                )
            except Exception as exception:
                logger.error(f"This is a primitive op dump error during forward output data collection: {exception}, "
                             f"primitive_name: {primitive_name}")
                raise DumpException(DumpException.FORWARD_DATA_COLLECTION_ERROR) from exception
            self.service_instance.inner_switch = False

        def wrapped_primitive_call(instance_self, *args, **kwargs):
            """
            包装后的 primitive 调用函数，添加输入和输出的 hook。

            Args:
                instance_self (object): primitive 的实例。
                *args: primitive 输入参数。
                **kwargs: primitive 关键字参数。

            Returns:
                Tensor/tuple: primitive 的返回值。
            """
            if not self.service_instance.primitive_switch:
                return origin_func(*args, **kwargs)
            if self.service_instance.inner_switch:
                return origin_func(*args, **kwargs)
            self.update_primitive_counters(primitive_name)
            current_count = self.primitive_counters.get(primitive_name, 0)
            updated_primitive_name = f"{Const.PRIMITIVE_PREFIX}{Const.SEP}{primitive_name}{Const.SEP}{current_count}"

            captured_grads_input, captured_grads_output = [], []

            try:
                hooked_inputs = hook_primitive_inputs(args, captured_grads_input, updated_primitive_name)
            except Exception as exception:
                logger.error(f"This is a primitive op dump error during input hooking: {exception}, "
                             f"primitive_name: {primitive_name}")
                raise DumpException(DumpException.INPUT_HOOK_ERROR) from exception

            if self.service_instance.inner_switch:
                return origin_func(*args, **kwargs)
            self.service_instance.inner_switch = True
            forward_primitive_name = f"{updated_primitive_name}{Const.SEP}{Const.FORWARD}"

            self.service_instance.data_collector.update_api_or_module_name(forward_primitive_name)
            self.service_instance.inner_switch = False

            pre_forward_hook(forward_primitive_name, instance_self, hooked_inputs, kwargs)
            try:
                out = origin_func(*hooked_inputs, **kwargs)
            except Exception as exception:
                logger.error(f"This is a primitive op dump error during function call: {exception}, "
                             f"primitive_name: {primitive_name}")
                raise DumpException(DumpException.FUNCTION_CALL_ERROR) from exception
            post_forward_hook(forward_primitive_name, instance_self, hooked_inputs, kwargs, out)

            try:
                out = hook_primitive_outputs(out, captured_grads_output, updated_primitive_name)
            except Exception as exception:
                logger.error(f"This is a primitive op dump error during output hooking: {exception}, "
                             f"primitive_name: {primitive_name}")
                raise DumpException(DumpException.OUTPUT_HOOK_ERROR) from exception

            return out

        return wrapped_primitive_call

    def update_primitive_counters(self, primitive_name):
        if primitive_name not in self.primitive_counters:
            self.primitive_counters[primitive_name] = 0
        else:
            self.primitive_counters[primitive_name] += 1
