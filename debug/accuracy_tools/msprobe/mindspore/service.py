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
from pathlib import Path
import functools
from mindspore.common.tensor import Tensor
from mindspore import ops

from msprobe.core.data_dump.data_collector import build_data_collector
from msprobe.core.data_dump.scope import BaseScope
from msprobe.mindspore.common.utils import get_rank_if_initialized
from msprobe.core.common.file_check import FileChecker, FileCheckConst, check_path_before_create
from msprobe.mindspore.common.log import logger
from msprobe.core.common.utils import Const
from msprobe.core.common.exceptions import DistributedNotInitializedError
from msprobe.mindspore.dump.hook_cell.api_registry import api_register
from msprobe.core.data_dump.data_processor.base import ModuleBackwardInputsOutputs, ModuleForwardInputsOutputs, ModuleBackwardInputs, ModuleBackwardOutputs


class Service:
    def __init__(self, config):
        self.model = None
        self.config = config
        self.config.level = self.config.level_ori
        self.data_collector = build_data_collector(config)
        self.switch = False
        self.current_iter = 0
        self.first_start = True
        self.current_rank = None
        self.primitive_counters = {}
        self.dump_iter_dir = None

    def build_hook(self, module_type, name):
        def forward_hook(api_or_module_name, module, input, output):
            self.data_collector.visit_and_clear_overflow_status(api_or_module_name)
            if not self.switch:
                return None
            if self.data_collector:
                module_input_output = ModuleForwardInputsOutputs(args=input, kwargs=module.input_kwargs, output=output)
                self.data_collector.forward_data_collect(api_or_module_name, module, pid, module_input_output)
                if self.data_collector.if_return_forward_new_output():
                    return self.data_collector.get_forward_new_output()
            return output

        def backward_hook(api_or_module_name, module, grad_input, grad_output):
            self.data_collector.visit_and_clear_overflow_status(api_or_module_name)
            if not self.switch:
                return
            if self.data_collector:
                module_input_output = ModuleBackwardInputsOutputs(grad_input=grad_input, grad_output=grad_output)
                self.data_collector.backward_data_collect(api_or_module_name, module, pid, module_input_output)

        pid = os.getpid()
        forward_name_template = name + Const.FORWARD
        backward_name_template = name + Const.BACKWARD
        forward_hook = functools.partial(forward_hook, forward_name_template)
        backward_hook = functools.partial(backward_hook, backward_name_template)

        def wrap_forward_hook(*args, **kwargs):
            return forward_hook(*args, **kwargs)
        
        def wrap_backward_hook(*args, **kwargs):
            return backward_hook(*args, **kwargs)
        
        return wrap_forward_hook, wrap_backward_hook

    def wrap_primitive(self, origin_func, primitive_name):
        service_instance = self

        # def create_input_backward_hook(captured_grads_input, num_tensors, updated_primitive_name):
        #     def input_backward_hook(grad):
        #         try:
        #             captured_grads_input.append(grad)
        #             if len(captured_grads_input) == num_tensors:
        #                 backward_primitive_name = f"{updated_primitive_name}.{Const.BACKWARD}"
        #                 service_instance.data_collector.visit_and_clear_overflow_status(backward_primitive_name)
        #                 new_module_input_output = ModuleBackwardInputs(grad_input=tuple(captured_grads_input))
        #                 service_instance.data_collector.backward_input_data_collect(
        #                     backward_primitive_name, service_instance, os.getpid(), new_module_input_output
        #                 )
        #                 captured_grads_input.clear()
        #
        #         except Exception as exception:
        #             raise Exception(f"This is a primitive op input_backward dump error: {exception}"
        #                             f", updated_primitive_name: {updated_primitive_name}")
        #     return input_backward_hook
        #
        # def create_output_backward_hook(captured_grads_output, num_output_tensors, updated_primitive_name):
        #     def output_backward_hook(grad):
        #         try:
        #             captured_grads_output.append(grad)
        #             if len(captured_grads_output) == num_output_tensors:
        #                 backward_primitive_name = f"{updated_primitive_name}.{Const.BACKWARD}"
        #                 service_instance.data_collector.visit_and_clear_overflow_status(backward_primitive_name)
        #                 new_module_input_output = ModuleBackwardOutputs(
        #                     grad_output=tuple(captured_grads_output)
        #                 )
        #                 service_instance.data_collector.backward_output_data_collect(
        #                     backward_primitive_name, service_instance, os.getpid(), new_module_input_output
        #                 )
        #                 # 释放 captured_grads_output 列表
        #                 captured_grads_output.clear()
        #         except Exception as exception:
        #             raise Exception(f"This is a primitive op output_backward dump error: {exception}"
        #                             f", updated_primitive_name: {updated_primitive_name}")
        #     return output_backward_hook

        def create_backward_hook(captured_grads, num_tensors, updated_primitive_name, hook_type):
            def backward_hook(grad):
                try:
                    captured_grads.append(grad)
                    if len(captured_grads) == num_tensors:
                        backward_primitive_name = f"{updated_primitive_name}.{Const.BACKWARD}"
                        service_instance.data_collector.visit_and_clear_overflow_status(backward_primitive_name)

                        if hook_type == 'input':
                            new_module_input_output = ModuleBackwardInputs(grad_input=tuple(captured_grads))
                            service_instance.data_collector.backward_input_data_collect(
                                backward_primitive_name, service_instance, os.getpid(), new_module_input_output
                            )
                        elif hook_type == 'output':
                            new_module_input_output = ModuleBackwardOutputs(grad_output=tuple(captured_grads))
                            service_instance.data_collector.backward_output_data_collect(
                                backward_primitive_name, service_instance, os.getpid(), new_module_input_output
                            )

                        captured_grads.clear()
                except Exception as exception:
                    raise Exception(f"This is a primitive op {hook_type}_backward dump error: {exception}"
                                    f", updated_primitive_name: {updated_primitive_name}")

            return backward_hook

        def hook_primitive_inputs(args, captured_grads_input, updated_primitive_name):
            hooked_inputs = []
            num_tensors = sum(isinstance(arg, Tensor) for arg in args)
            input_backward_hook = create_backward_hook(captured_grads_input, num_tensors, updated_primitive_name,
                                                       'input')
            for idx, arg in enumerate(args):
                if isinstance(arg, Tensor):
                    arg_hooked = ops.HookBackward(input_backward_hook)(arg)
                    hooked_inputs.append(arg_hooked)
                else:
                    hooked_inputs.append(arg)
            return hooked_inputs

        def hook_primitive_outputs(out, captured_grads_output, updated_primitive_name):
            num_output_tensors = sum(
                isinstance(tensor, Tensor) for tensor in out if isinstance(out, tuple)) if isinstance(out, tuple) else 1
            output_backward_hook = create_backward_hook(captured_grads_output, num_output_tensors,
                                                        updated_primitive_name, 'output')

            if isinstance(out, Tensor):
                return ops.HookBackward(output_backward_hook)(out)
            elif isinstance(out, tuple):
                hooked_outputs = []
                for tensor in out:
                    if isinstance(tensor, Tensor):
                        hooked_outputs.append(ops.HookBackward(output_backward_hook)(tensor))
                    else:
                        hooked_outputs.append(tensor)
                return tuple(hooked_outputs)
            return out

        def func(self, *args, **kwargs):
            try:
                service_instance._update_primitive_counters(primitive_name)
                current_count = service_instance.primitive_counters[primitive_name]
                updated_primitive_name = f"{Const.PRIMITIVE_PREFIX}.{primitive_name}.{current_count}"
                captured_grads_input, captured_grads_output = [], []

                if not service_instance.switch:
                    return origin_func(*args, **kwargs)

                # hooked_inputs = []
                # num_tensors = sum(isinstance(arg, Tensor) for arg in args)
                # input_backward_hook = create_input_backward_hook(captured_grads_input, num_tensors, updated_primitive_name)
                # for idx, arg in enumerate(args):
                #     if isinstance(arg, Tensor):
                #         arg_hooked = ops.HookBackward(input_backward_hook)(arg)
                #         hooked_inputs.append(arg_hooked)
                #     else:
                #         hooked_inputs.append(arg)
                hooked_inputs = hook_primitive_inputs(args, captured_grads_input, updated_primitive_name)

                out = origin_func(*hooked_inputs, **kwargs)
                forward_primitive_name = f"{updated_primitive_name}.{Const.FORWARD}"
                service_instance.data_collector.visit_and_clear_overflow_status(forward_primitive_name)
                if service_instance.data_collector:
                    module_input_output = ModuleForwardInputsOutputs(args=hooked_inputs, kwargs=kwargs, output=out)
                    service_instance.data_collector.forward_data_collect(forward_primitive_name, self,
                                                                         os.getpid(), module_input_output)
                    if service_instance.data_collector.if_return_forward_new_output():
                        out = service_instance.data_collector.get_forward_new_output()
                out = hook_primitive_outputs(out, captured_grads_output, updated_primitive_name)
                # num_output_tensors = sum(isinstance(tensor, Tensor) for tensor in out if isinstance(out, tuple)) if isinstance(out, tuple) else 1
                # print(f"Arguments(out): type={type(out)}")  # 打印每个 arg 的类型
                # output_backward_hook = create_output_backward_hook(captured_grads_output, num_output_tensors, updated_primitive_name)
                #
                # if isinstance(out, Tensor):
                #     out = ops.HookBackward(output_backward_hook)(out)
                # elif isinstance(out, tuple):
                #     hooked_outputs = []
                #     for tensor in out:
                #         if isinstance(tensor, Tensor):
                #             hooked_outputs.append(ops.HookBackward(output_backward_hook)(tensor))
                #         else:
                #             hooked_outputs.append(tensor)
                #     out = tuple(hooked_outputs)

                return out
            except Exception as exception:
                raise Exception(f"This is a primitive op dump error: {exception}"
                                f", primitive_name: {primitive_name}")
        return func

    def _update_primitive_counters(self, primitive_name):
        if primitive_name not in self.primitive_counters:
            self.primitive_counters[primitive_name] = 0
        else:
            self.primitive_counters[primitive_name] += 1

    def register_hooks(self):
            primitive_set = set()
            for name, cell in self.model.cells_and_names():
                for pname, primitive in cell._primitives.items():
                    primitive_set.add((pname, primitive))

            for pname, primitive in primitive_set:
                NewPrimitive = type('NewPrimitive', (primitive.__class__,), {'__call__': self.wrap_primitive(primitive.__call__, pname)})
                primitive.__class__ = NewPrimitive

    def step(self):
        self.current_iter += 1
        self.data_collector.update_iter(self.current_iter)

    def start(self, model=None):
        self.model = model
        if self.config.step and self.current_iter > max(self.config.step):
            self.stop()
            raise Exception("msprobe: exit after iteration {}".format(max(self.config.step)))
        if self.config.step and self.current_iter not in self.config.step:
            return
        if self.first_start:
            try:
                self.current_rank = get_rank_if_initialized()
            except DistributedNotInitializedError:
                self.current_rank = None

            if self.config.rank and self.current_rank not in self.config.rank:
                return
            self.register_hook_new()
            self.first_start = False
        self.switch = True
        logger.info_on_rank_0(f"Dump switch is turned on at step {self.current_iter}. ")
        self.create_dirs()
        logger.info_on_rank_0(f"Dump data will be saved in {self.dump_iter_dir}.")

    def stop(self):
        if self.config.step and self.current_iter not in self.config.step:
            return
        if self.config.rank and self.current_rank not in self.config.rank:
            return
        self.switch = False
        self.data_collector.write_json()

    def create_dirs(self):
        check_path_before_create(self.config.dump_path)
        if not os.path.exists(self.config.dump_path):
            Path(self.config.dump_path).mkdir(mode=0o750, exist_ok=True)
        file_check = FileChecker(self.config.dump_path, FileCheckConst.DIR)
        file_check.common_check()
        self.dump_iter_dir = os.path.join(self.config.dump_path, f"step{self.current_iter}")
        cur_rank = self.current_rank if self.current_rank is not None else ''
        dump_dir = os.path.join(self.dump_iter_dir, f"rank{cur_rank}")
        if not os.path.exists(dump_dir):
            Path(dump_dir).mkdir(mode=0o750, parents=True, exist_ok=True)
        if self.config.task in self.data_collector.tasks_need_tensor_data:
            dump_data_dir = os.path.join(dump_dir, "dump_tensor_data")
            Path(dump_data_dir).mkdir(mode=0o750, exist_ok=True)
        else:
            dump_data_dir = None

        dump_file_path = os.path.join(dump_dir, "dump.json")
        stack_file_path = os.path.join(dump_dir, "stack.json")
        construct_file_path = os.path.join(dump_dir, "construct.json")
        self.data_collector.update_dump_paths(
            dump_file_path, stack_file_path, construct_file_path, dump_data_dir, None)
        
    def register_hook_new(self):
        logger.info_on_rank_0("The {} hook function is successfully mounted to the model.".format(self.config.task))
        if self.config.level == "L1":
            # api_register.initialize_hook(functools.partial(self.build_hook, BaseScope.Module_Type_API))
            # api_register.api_set_hook_func()
            if self.model:
                self.register_hooks()
    
    

