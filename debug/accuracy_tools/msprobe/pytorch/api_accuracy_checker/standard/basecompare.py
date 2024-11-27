import torch
import numpy as np
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import get_abs_bench_with_eps, get_abs_err, \
    get_finite_and_infinite_mask, get_small_value_mask
from msprobe.pytorch.api_accuracy_checker.standard.result import AccResult

class BaseConfig:
    _small_value = {
        torch.float16: 1e-3,
        torch.bfloat16: 1e-3,
        torch.float32: 1e-6,
        "default": 1e-6
        }
    _small_value_atol = {
        torch.float16: 1e-5,
        torch.bfloat16: 1e-5,
        torch.float32: 1e-9,
        "default": 1e-9
        }
    _rtol = {
        torch.float16: 1e-3,
        torch.bfloat16: 4e-3,
        torch.float32: 1e-6,
        "default": 1e-6  # 默认值也放在配置类中
    }
    
    @classmethod
    def get_small_valuel(cls, dtype):
        return cls._small_value.get(dtype, cls._small_value["default"])
    
    @classmethod
    def get_small_value_atol(cls, dtype):
        return cls._small_value_atol.get(dtype, cls._small_value_atol["default"])
    
    @classmethod
    def get_rtol(cls, dtype):
        return cls._rtol.get(dtype, cls._rtol["default"])

class BaseCompare:
    def __init__(self, bench_output, device_output, compare_column, dtype=None):
        self.bench_output = bench_output
        self.device_output = device_output
        if not isinstance(bench_output, np.ndarray) or not isinstance(device_output, np.ndarray):
            raise TypeError("The input should be numpy array")
        self.compare_column = compare_column
        self.dtype = dtype

    def pre_compare(self):
        pass
    
    def compare(self):
        self.pre_compare()
        metrics = self.compute_metrics()
        self.post_compare(metrics)
    
    def compute_metrics(self):
        metrics = {}
        return metrics
    
    def post_compare(self, metrics):
        self.compare_column.update(metrics)

    def get_small_value_threshold(self):
        small_value = BaseConfig.get_small_valuel(self.dtype)
        small_value_atol = BaseConfig.get_small_value_atol(self.dtype)
        return small_value, small_value_atol
    
    def stat_abs_bench_with_eps(self):
        abs_bench, abs_bench_with_eps = get_abs_bench_with_eps(self.bench_output, self.dtype)
        return abs_bench, abs_bench_with_eps
    
    def stat_abs_error(self):
        abs_err = get_abs_err(self.bench_output, self.device_output)
        return abs_err
    
    def stat_finite_and_infinite_mask(self):
        both_finite_mask, inf_nan_mask = get_finite_and_infinite_mask(self.bench_output, self.device_output)
        return both_finite_mask, inf_nan_mask
    
    def stat_small_value_mask(self, abs_bench, both_finite_mask, small_value):
        small_value_mask = get_small_value_mask(abs_bench, both_finite_mask, small_value)
        return small_value_mask
    
    
