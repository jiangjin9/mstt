import os
import zlib
import mindspore as ms
import numpy as np

from atat.core.common.utils import Const
from atat.core.data_dump.data_processor.base import BaseDataProcessor


class MindsporeDataProcessor(BaseDataProcessor):
    mindspore_special_type = (ms.Tensor)
    
    def __init__(self, config, data_writer):
        super().__init__(config, data_writer)
        self.mindspore_object_key = {
            "dtype": self.analyze_dtype_in_kwargs
        }

    @staticmethod
    def get_md5_for_tensor(x):
        if x.dtype == ms.bfloat16:
            x = x.to(ms.float32)
        tensor_bytes = x.asnumpy().tobytes()
        crc32_hash = zlib.crc32(tensor_bytes)
        return f"{crc32_hash:08x}"

    @staticmethod
    def analyze_dtype_in_kwargs(element):
        single_arg = {}
        single_arg.update({"type": "mindspore.dtype"})
        single_arg.update({"value": str(element)})
        return single_arg

    @staticmethod
    def get_stat_info(data):
        if data.size == 0:
            tensor_max = None
            tensor_min = None
            tensor_mean = None
            tensor_norm = None
        elif data.dtype == np.bool_:
            tensor_max = True in data
            tensor_min = False not in data
            tensor_mean = None
            tensor_norm = None
        elif not data.shape:
            tensor_max = data.astype(np.float32).tolist()
            tensor_min = data.astype(np.float32).tolist()
            tensor_mean = data.astype(np.float32).tolist()
            tensor_norm = None
        else:
            tensor_max = data.max().astype(np.float32).tolist()
            tensor_min = data.min().astype(np.float32).tolist()
            tensor_mean = data.astype(np.float32).mean().tolist()
            tensor_norm = None

        return tensor_max, tensor_min, tensor_mean, tensor_norm
    
    @classmethod
    def get_special_types(cls):
        return super().get_special_types() + cls.mindspore_special_type

    def _analyze_tensor(self, tensor, suffix):
        saved_tensor = tensor.asnumpy()
        tensor_max, tensor_min, tensor_mean, tensor_norm = self.get_stat_info(saved_tensor)

        tensor_json = {}
        tensor_json.update({'type': 'mindspore.Tensor'})
        tensor_json.update({'dtype': str(tensor.dtype)})
        tensor_json.update({"shape": tensor.shape})
        tensor_json.update({"Max": tensor_max})
        tensor_json.update({"Min": tensor_min})
        tensor_json.update({"Mean": tensor_mean})
        tensor_json.update({"Norm": tensor_norm})
        if self.config.summary_mode == "md5":
            tensor_md5 = self.get_md5_for_tensor(tensor)
            tensor_json.update({"md5": tensor_md5})
        return tensor_json

    def analyze_single_element(self, element, suffix_stack):
        if suffix_stack and suffix_stack[-1] in self.mindspore_object_key:
            return self.mindspore_object_key[suffix_stack[-1]](element)

        converted_numpy, numpy_type = self._convert_numpy_to_builtin(element)
        if converted_numpy is not element:
            return self._analyze_numpy(converted_numpy, numpy_type)
        if isinstance(element, ms.Tensor):
            return self._analyze_tensor(element, Const.SEP.join(suffix_stack))

        if isinstance(element, (bool, int, float, str, slice)):
            return self._analyze_builtin(element)

    def analyze_element(self, element):
        return self.recursive_apply_transform(element, self.analyze_single_element)

    
class StatisticsDataProcessor(MindsporeDataProcessor):
    pass


class TensorDataProcessor(MindsporeDataProcessor):
    
    def _analyze_tensor(self, tensor, suffix):
        self.data_path = self.data_writer.dump_tensor_data_dir
        dump_data_name = (self.current_api_or_module_name + Const.SEP + self.api_data_category + Const.SEP +
                          suffix + ".npy")
        file_path = os.path.join(self.data_writer.dump_tensor_data_dir, dump_data_name)
        single_arg = super()._analyze_tensor(tensor, suffix)
        single_arg.update({"data_name": dump_data_name})
        tensor = tensor.asnumpy()
        np.save(file_path, tensor)
        return single_arg


class OverflowCheckDataProcessor(MindsporeDataProcessor):
    pass


class FreeBenchmarkDataProcessor(MindsporeDataProcessor):
    pass