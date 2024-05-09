import os
import torch
import numpy as np
import inspect
import fcntl
import json
from pathlib import Path
from .module_processer import ModuleProcesser
import ..dump.utils import DumpUtil


class DataWriter: # TODO: UT
    batch_size = 1000
    cache_data = {"data":{}}
    cache_stack = {}
    cache_construct = {}

    def __init__(self, init_json=None) -> None:
        self.dump_count = 0
        self.init_json = init_json

    def update_data(self, new_data):
        DataWriter.cache_data["data"].update(new_data)
        if len(self.cache_data["data"]) >= self.batch_size:
            self.write_data_json(DumpUtil.dump_file_path)

    def update_stack(self, new_data):
        DataWriter.cache_stack.update(new_data)

    def update_construct(self, new_data):
        DataWriter.cache_construct.update(new_data)

    def write_data_json(self, file_path):
        if Path(file_path).exists() and os.path.getsize(file_path) > 0:
            with open(file_path, "r+")  as f:
                fcntl.flock(f, fcntl.LOCK_EX)
                data_to_write = json.load(f)
                fcntl.flock(f, fcntl.LOCK_UN)
        else:
                self.init_json['data_path'] = DumpUtil.dump_data_dir
                data_to_write = self.init_json
        data_to_write['data'].update(self.cache_data['data'])
        with open(file_path, 'w+') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(data_to_write, f, indent=1)
            fcntl.flock(f, fcntl.LOCK_UN)

        DataWriter.cache_data["data"].clear()

    def write_stack_info_json(self, file_path):
        with open(file_path, 'w+') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(self.cache_stack, f, indent=1)
            fcntl.flock(f, fcntl.LOCK_UN)

    def write_construct_info_json(self, file_path):
        with open(file_path, 'w+') as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            json.dump(self.cache_construct, f, indent=1)
            fcntl.flock(f, fcntl.LOCK_UN)

    def write_json(self):
        self.write_data_json(DumpUtil.dump_file_path)
        self.write_stack_info_json(DumpUtil.stack_file_path)
        self.write_construct_info_json(DumpUtil.construct_file_path)


class DataCollecter:
    rank = os.getpid() + 100000
    pkl_name = ""
    module_count = {}
    mkdir_flag = True

    def __init__(self, collection_mode, summary_mode, real_data) -> None:
        self.collection_mode = collection_mode
        self.summary_mode = summary_mode
        self.real_data = real_data

        self.data_path = DumpUtil.dump_data_dir
        self.data_info = {}
        self.data_processer = DataProcesser(summary_mode, False, real_data)


class DataProcesser:
    def __init__(self, mode, need_api_checker=False, is_save_data=False):
        self.mode = mode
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
        type_mapping ={
            np.integer: int,
            np.floating: float,
            np.bool_: bool,
            np.complexfloating: complex,
            np.str_: str,
            np.bytes: bytes,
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
        data_clone = data.clone().detach()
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
            tensor_max = torch._C.VariableFunctionasClass.max(data_clone).item()
            tensor_min = torch._C.VariableFunctionasClass.min(data_clone).item()
            tensor_mean = torch._C.VariableFunctionasClass.mean(data_clone).item()
            tensor_norm = torch._C.VariableFunctionasClass.norm(data_clone).item()

        return tensor_max, tensor_min, tensor_mean, tensor_norm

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
        tensor_max, tensor_min, tensor_mean, tensor_norm = self.get_stat_info(arg)

        single_arg = {}
        single_arg.update({'type':'torch.Tensor'})
        single_arg.update({'dtype': str(arg.dtype)})
        single_arg.update({"shape": arg.shape})
        single_arg.update({"Max": tensor_max})
        single_arg.update({"Min": tensor_min})
        single_arg.update({"Mean": tensor_mean})
        single_arg.update({"Norm": tensor_norm})
        single_arg.update({"requires_grad": arg.requires_grad})

        if self.is_save_data:
            self.data_path = DumpUtil.dump_data_dir
            dump_data_name = self.api_name + "." + str(self.args_num) + ".pt"
            file_path = os.path.join(DumpUtil.dump_data_dir, dump_data_name)

            torch.save(arg, file_path)
            self.args_num += 1
            single_arg.update({"data_name": dump_data_name})
        return single_arg



