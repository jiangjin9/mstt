import torch
import zlib
import numpy as np
import os, inspect
from dataclasses import dataclass
from typing import Tuple, List, Dict, Optional, Union
from ..common.exceptions import CalibratorException
from ..common.utils import Const

def build_data_processor(task, task_config, data_writer):
    if task == DataProcessor.full:
        pass
    elif task == DataProcessor.summary:
        return DataProcessor(task_config, data_writer)
    elif task == DataProcessor.overflow:
        pass
    else:
        raise CalibratorException(CalibratorException.INVALID_PARAM_ERROR,
                                  "task should be in [{}, {}, {}]".format(
                                      DataProcessor.full,
                                      DataProcessor.summary,
                                      DataProcessor.overflow
                                  ))


@dataclass
class ModuleForwardInputsOutputs:
    args: Optional[Tuple]
    kwargs: Optional[Dict]
    output: Union[Tuple, torch.Tensor]


@dataclass
class ModuleBackwardInputsOutputs:
    grad_output: Optional[Tuple]
    grad_input: Optional[Tuple]


class DataProcessor:
    full = "tensor"
    summary = "summary"
    overflow = "overflow"

    def __init__(self, task_config, data_writer, need_api_checker=False, is_save_data=False):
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
        self.task_config = task_config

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

        if self.task_config.md5:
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

    def _analyze_tensor(self, tensor):
        tensor_max, tensor_min, tensor_mean, tensor_norm, tensor_md5 = self.get_stat_info(tensor)

        tensor_json = {}
        tensor_json.update({'type': 'torch.Tensor'})
        tensor_json.update({'dtype': str(tensor.dtype)})
        tensor_json.update({"shape": tensor.shape})
        tensor_json.update({"Max": tensor_max})
        tensor_json.update({"Min": tensor_min})
        tensor_json.update({"Mean": tensor_mean})
        tensor_json.update({"Norm": tensor_norm})
        tensor_json.update({"requires_grad": tensor.requires_grad})
        if tensor_md5:
            tensor_json.update({"md5": tensor_md5})

        return tensor_json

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


class FullTensorDataProcessor(DataProcessor):
    def _analyze_tensor(self, tensor):

        self.data_path = self.data_writer.dump_tensor_data_dir
        dump_data_name = self.api_name + Const.SEP + str(self.args_num) + ".pt"
        file_path = os.path.join(self.data_writer.dump_tensor_data_dir, dump_data_name)
        torch.save(tensor, file_path)
        self.args_num += 1
        single_arg = super()._analyze_tensor(tensor)
        single_arg.update({"data_name": dump_data_name})