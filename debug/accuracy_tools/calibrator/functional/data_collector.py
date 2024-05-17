from dataclasses import dataclass
from typing import Tuple, List, Dict, Optional, Union
import os
import torch
import zlib
import numpy as np
import inspect
import json
from pathlib import Path
from ..pytorch.module_processer import ModuleProcesser
# import ..dump.utils import DumpUtil
from .scope import BaseScope, APIRangeScope, ModuleRangeScope, build_scope
from ..common.log import print_info_log, print_info_log_rank_0, print_error_log_rank_0
from ..common.utils import Const, get_rank_if_initialized
from ..common.file_check import FileOpen


def build_collect_data(config):
    return DataCollector(config)
    # if config.task == "overflow_check":
    #     return OverflowCollector(config)
    # elif config.task == "summary":
    #     return SummaryCollector(config)
    # elif config.task == "md5":
    #     return MD5Collector(config)
    # elif config.task == "full":
    #     return FullCollector(config)


@dataclass
class ModuleForwardInputsOutputs:
    args: Optional[Tuple]
    kwargs: Optional[Dict]
    output: Union[Tuple, torch.Tensor]


@dataclass
class ModuleBackwardInputsOutputs:
    grad_output: Optional[Tuple]
    grad_input: Optional[Tuple]


class DataCollector:
    tasks = ["overflow_check", "summary", "md5", "full"]
    tasks_need_tensor_data = ["overflow_check", "full"]

    def __init__(self, config):
        self.config = config
        self.data_writer = DataWriter()
        self.data_processer = DataProcesser(self.data_writer)
        self.module_count = {}
        self.scope = ModuleRangeScope(self.config.scope, self.config.api_list)

    @property
    def dump_data_dir(self):
        return self.data_writer.dump_tensor_data_dir

    @property
    def dump_file_path(self):
        return self.data_writer.dump_file_path

    def write_json(self):
        self.data_writer.write_json()

    def __call__(self, name_template, module_type, module, pid, module_input_output):
        name = name_template
        if module_type == BaseScope.Module_Type_Module:
            try:  # ??todo why try except
                index = self.module_count_func(name, name_template)
            except IndexError as e:
                index = None
                pass
            name = name_template.format(index)
        self.scope.begin_module(name)
        if self.scope.check(name):
            print_info_log(f"Calibrator is collecting data on {name}.")
            if pid == os.getpid():
                # self.data_writer.process_dir(args, output)
                if "forward" in name:
                    data_info = self.data_processer.analyze_forward(name, module_input_output)
                    self.data_writer.update_stack(self.data_processer.analyze_api_call_stack(name))
                else:
                    data_info = self.data_processer.analyze_backward(name, module_input_output)
                self.data_writer.update_data(data_info)
                self.data_writer.update_construct({name: ModuleProcesser.api_parent_node})
                self.data_writer.update_construct(ModuleProcesser.module_node)
        self.scope.end_module(name)
        if hasattr(module, "input_args"):
            del module.input_args
        if hasattr(module, "input_kwargs"):
            del module.input_kwargs

    def module_count_func(self, name, name_template):
        module_name = name.split(".")[-3]
        if "forward" in name_template:
            if module_name not in self.module_count:
                self.module_count[module_name] = [0, [0]]
            else:
                if self.module_count[module_name][-1] and \
                        self.module_count[module_name][0] != self.module_count[module_name][-1][-1]:
                    self.module_count[module_name][-1].pop()
                self.module_count[module_name][0] += 1
                self.module_count[module_name][-1].append(self.module_count[module_name][0])
            index = self.module_count[module_name][0]
        else:
            backward_stack = self.module_count[module_name][-1] if module_name in self.module_count else []
            if not backward_stack:
                index = "abnormal"
            else:
                index = backward_stack.pop()
        return index

    def update_dump_paths(self, *args):
        self.data_writer.update_dump_paths(*args)
        self.data_writer.initialize_json_file(task=self.config.task, level=self.config.level)

    def generate_compare_script(self):
        template_path = os.path.join(os.path.dirname(__file__), '..', 'common', "compare_script.template")
        pkl_dir = os.path.dirname(self.dump_file_path)
        compare_script_path = os.path.join(pkl_dir, "compare_data.py")
        is_api_stack = "True" if self.config.task == Const.API_STACK else "False"

        try:
            with FileOpen(template_path, 'r') as ftemp, \
                    os.fdopen(os.open(compare_script_path, Const.WRITE_FLAGS, Const.WRITE_MODES), 'w+') as fout:
                code_temp = ftemp.read()
                fout.write(code_temp % (self.dump_file_path, self.dump_data_dir, is_api_stack))
        except OSError:
            print_error_log_rank_0(f"Failed to open file. Please check file {template_path} or path {pkl_dir}.")

        print_info_log_rank_0(f"Generate compare script successfully which is {compare_script_path}.")


class DataWriter:  # TODO: UT
    # dump_json_name = "dump.json"
    # stack_json_name = "stack.json"
    # construct_json_name = "construct.json"

    def __init__(self, init_json=None) -> None:
        self.dump_count = 0
        self.init_json = init_json
        self.dump_file_path = None  # os.path.join(dump_dir, DataWriter.dump_json_name)
        self.stack_file_path = None  # os.path.join(dump_dir, DataWriter.stack_json_name)
        self.construct_file_path = None  # os.path.join(dump_dir, DataWriter.construct_json_name)
        self.dump_tensor_data_dir = None
        self.batch_size = 1000
        self.cache_data = {"data": {}}
        self.cache_stack = {}
        self.cache_construct = {}

    def initialize_json_file(self, **kwargs):
        kwargs.update({"dump_data_dir": self.dump_tensor_data_dir, "data": {}})
        with open(self.dump_file_path, 'w') as f:
            json.dump(kwargs, f)

        if os.path.exists(self.stack_file_path):
            os.remove(self.stack_file_path)
        Path(self.stack_file_path).touch()

        if os.path.exists(self.construct_file_path):
            os.remove(self.construct_file_path)
        Path(self.construct_file_path).touch()

    def update_dump_paths(self, dump_file_path, stack_file_path, construct_file_path, dump_data_dir):
        self.dump_file_path = dump_file_path
        self.stack_file_path = stack_file_path
        self.construct_file_path = construct_file_path
        self.dump_tensor_data_dir = dump_data_dir

    def update_data(self, new_data):
        self.cache_data["data"].update(new_data)
        if len(self.cache_data["data"]) >= self.batch_size:
            self.write_data_json(self.dump_file_path)

    def update_stack(self, new_data):
        self.cache_stack.update(new_data)

    def update_construct(self, new_data):
        self.cache_construct.update(new_data)

    def write_data_json(self, file_path):
        import fcntl
        if Path(file_path).exists() and os.path.getsize(file_path) > 0:
            with open(file_path, "r+") as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                data_to_write = json.load(f)
                fcntl.flock(f, fcntl.LOCK_UN)
        else:
            self.init_json['data_path'] = self.dump_tensor_data_dir
            data_to_write = self.init_json
        data_to_write['data'].update(self.cache_data['data'])
        with open(file_path, 'w+') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(data_to_write, f, indent=1)
            fcntl.flock(f, fcntl.LOCK_UN)

        self.cache_data["data"].clear()

    def write_stack_info_json(self, file_path):
        import fcntl
        with open(file_path, 'w+') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(self.cache_stack, f, indent=1)
            fcntl.flock(f, fcntl.LOCK_UN)

    def write_construct_info_json(self, file_path):
        import fcntl
        with open(file_path, 'w+') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(self.cache_construct, f, indent=1)
            fcntl.flock(f, fcntl.LOCK_UN)

    def write_json(self):
        self.write_data_json(self.dump_file_path)
        self.write_stack_info_json(self.stack_file_path)
        self.write_construct_info_json(self.construct_file_path)


class DataProcesser:
    def __init__(self, data_writer, need_api_checker=False, is_save_data=False):
        self.data_writer = data_writer
        self.is_save_data = is_save_data
        self.need_api_checker = need_api_checker
        self.args_num = 0
        self.api_info_struct = {}
        self.stack_info_struct = {}
        self.torch_object_key = {
            "device": self.analyze_device_in_kwargs,
            "dtype": self.analyze_dtype_in_kwargs
        }
        self.api_name = None

    @staticmethod
    def get_md5_for_tensor(x):
        if x.dtype == torch.bfloat16:
            x = x.float()
        tensor_bytes = x.cpu().detach().numpy().tobytes()
        crc32_hash = zlib.crc32(tensor_bytes)
        return f"{crc32_hash:08x}"

    @staticmethod
    def analyze_device_in_kwargs(element):
        single_arg = {}
        single_arg.update({'type': "torch.device"})
        if not isinstance(element, str):
            if hasattr(element, "index"):
                device_value = element.type + ":" + str(element.index)
            else:
                device_value = element.type
            single_arg.update({"value": device_value})
        else:
            single_arg.update({"value": element})
        return single_arg

    @staticmethod
    def analyze_dtype_in_kwargs(element):
        single_arg = {}
        single_arg.update({"type": "torch.dtype"})
        single_arg.update({"value": str(element)})
        return single_arg

    @staticmethod
    def _convert_numpy_to_builtin(arg):
        type_mapping = {
            np.integer: int,
            np.floating: float,
            np.bool_: bool,
            np.complexfloating: complex,
            np.str_: str,
            np.byte: bytes,
            np.unicode_: str
        }
        for numpy_type, builtin_type in type_mapping.items():
            if isinstance(arg, numpy_type):
                return builtin_type(arg), type(arg).__name__
        return arg, ''

    def _analyze_numpy(self, value, numpy_type):
        single_arg = {}
        if not self.need_api_checker or self.is_save_data:
            self.args_num += 1
        single_arg.update({"type": numpy_type})
        single_arg.update({"value": value})
        return single_arg

    def get_stat_info(self, data):
        if data.is_meta:
            return
        data_clone = data.detach()
        if data_clone.numel() == 0:
            tensor_max = None
            tensor_min = None
            tensor_mean = None
            tensor_norm = None
        elif data_clone.dtype == torch.bool:
            tensor_max = True in data_clone
            tensor_min = False not in data_clone
            tensor_mean = None
            tensor_norm = None
        elif not len(data_clone.shape):
            tensor_max = data_clone.item()
            tensor_min = tensor_max
            tensor_mean = tensor_max
            tensor_norm = tensor_max
        else:
            data_clone = data_clone.float() #???
            tensor_max = torch._C._VariableFunctionsClass.max(data_clone).item()
            tensor_min = torch._C._VariableFunctionsClass.min(data_clone).item()
            tensor_mean = torch._C._VariableFunctionsClass.mean(data_clone).item()
            tensor_norm = torch._C._VariableFunctionsClass.norm(data_clone).item()

        if self.config.task_config.md5:
            tensor_md5 = self.get_md5_for_tensor(data)
        else:
            tensor_md5 = None
        return tensor_max, tensor_min, tensor_mean, tensor_norm, tensor_md5

    def _analyze_builtin(self, arg):
        single_arg = {}
        if self.is_save_data:
            self.args_num += 1
        if isinstance(arg, slice):
            single_arg.update({"type": "slice"})
            single_arg.update({"value": [arg.start, arg.stop, arg.step]})
        else:
            single_arg.update({"type": type(arg).__name__})
            single_arg.update({"value": arg})
        return single_arg

    def _analyze_tensor(self, arg):
        tensor_max, tensor_min, tensor_mean, tensor_norm, tensor_md5 = self.get_stat_info(arg)

        single_arg = {}
        single_arg.update({'type': 'torch.Tensor'})
        single_arg.update({'dtype': str(arg.dtype)})
        single_arg.update({"shape": arg.shape})
        single_arg.update({"Max": tensor_max})
        single_arg.update({"Min": tensor_min})
        single_arg.update({"Mean": tensor_mean})
        single_arg.update({"Norm": tensor_norm})
        single_arg.update({"requires_grad": arg.requires_grad})
        if tensor_md5:
            single_arg.update({"md5": tensor_md5})

        if self.is_save_data:
            self.data_path = self.data_writer.dump_tensor_data_dir
            dump_data_name = self.api_name + "." + str(self.args_num) + ".pt"
            file_path = os.path.join(self.data_writer.dump_tensor_data_dir, dump_data_name)

            torch.save(arg, file_path)
            self.args_num += 1
            single_arg.update({"data_name": dump_data_name})
        return single_arg

    def analyze_element(self, element):
        if isinstance(element, (list, tuple)):
            out = [self.analyze_element(item) for item in element]
            return out

        if isinstance(element, dict):
            out_dict = {}
            for key, value in element.items():
                if key in self.torch_object_key.keys():
                    fun = self.torch_object_key[key]
                    out_dict[key] = fun(value)
                else:
                    out_dict[key] = self.analyze_element(value)
            return out_dict

        converted_numpy, numpy_type = self._convert_numpy_to_builtin(element)
        if converted_numpy is not element:
            return self._analyze_numpy(converted_numpy, numpy_type)

        if isinstance(element, torch.Tensor):
            return self._analyze_tensor(element)

        if isinstance(element, (bool, int, float, str, slice)):
            return self._analyze_builtin(element)

    @staticmethod
    def analyze_api_call_stack(name):
        stack_str = []
        for (_, path, line, func, code, _) in inspect.stack()[5:]:
            if not code:
                continue
            stack_line = " ".join([
                "File", ", ".join([
                    path,
                    " ".join(["line", str(line)]),
                    " ".join(["in", func]),
                    " ".join(["\n", code[0].strip()])
                ])
            ])
            stack_str.append(stack_line)
        stack_info_struct = {name: stack_str}
        return stack_info_struct

    def analyze_forward(self, name,
                        module_input_output: Union[ModuleForwardInputsOutputs, ModuleBackwardInputsOutputs]):
        self.api_name = name
        self.args_num = 0
        args_info_list = self.analyze_element(module_input_output.args)
        kwargs_info_list = self.analyze_element(module_input_output.kwargs)
        output_info_list = self.analyze_element(module_input_output.output)
        api_info_struct = {name: {"input_args": args_info_list,
                                  "input_kwargs": kwargs_info_list,
                                  "output": output_info_list}}
        return api_info_struct

    def analyze_backward(self, name,
                         module_input_output: Union[ModuleForwardInputsOutputs, ModuleBackwardInputsOutputs]):
        self.api_name = name
        self.args_num = 0
        input_info_list = self.analyze_element(module_input_output.grad_input)
        output_info_list = self.analyze_element(module_input_output.grad_output)
        api_info_struct = {name: {"input_args": input_info_list, "output": output_info_list}}  # TODO: magic str
        return api_info_struct

