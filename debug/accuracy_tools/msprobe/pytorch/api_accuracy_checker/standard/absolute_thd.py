import torch
import numpy as np

from msprobe.pytorch.api_accuracy_checker.compare.algorithm import check_inf_nan_value, check_norm_value, \
    check_small_value
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseConfig, BaseCompare
from msprobe.pytorch.api_accuracy_checker.standard.result import AccResult

class AbolutethdConfig(BaseConfig):
    _rtol = {
        torch.float16: 1e-3,
        torch.bfloat16: 4e-3,
        torch.float32: 1e-6,
        "default": 1e-6  # 默认值也放在配置类中
    }

    # 提供一个公共方法来获取rtol值
    @classmethod
    def get_rtol(cls, dtype):
        return cls._rtol.get(dtype, cls._rtol["default"])



class AbsolutethdCompare(BaseCompare):
    def __init__(self, bench_output, device_output, compare_column, dtype=None):
        self.bench_output = bench_output
        self.device_output = device_output
        if not isinstance(bench_output, np.ndarray) or not isinstance(device_output, np.ndarray):
            raise TypeError("The input should be numpy array")

        self.compare_column = compare_column
        self.dtype = dtype
        self.rtol = self.get_rtol()
        self.abs_bench, self.abs_bench_with_eps = self.stat_abs_bench_with_eps()
        self.both_finite_mask, self.inf_nan_mask = self.stat_finite_and_infinite_mask()

    def get_rtol(self):
        return AbolutethdConfig.get_rtol(self.dtype)
    
    def get_rel_err(self, abs_bench_with_eps):
        abs_err = self.stat_abs_error()
        rel_err = abs_err / abs_bench_with_eps
        return rel_err
    
    def get_normal_value_mask(self, small_value_mask):
        return np.logical_and(self.both_finite_mask, np.logical_not(small_value_mask))

    def compute_with_golden(self):

        rel_err = self.get_rel_err(self.abs_bench_with_eps)
        
        small_value, small_value_atol = self.get_small_value_threshold()

        small_value_mask = self.stat_small_value_mask(self.abs_bench, self.both_finite_mask, small_value)
        normal_value_mask = self.get_normal_value_mask(small_value_mask)
        inf_nan_error_ratio = check_inf_nan_value(self.inf_nan_mask, self.bench_output, self.device_output, self.dtype,
                                                  self.rtol)
        rel_err_ratio = check_norm_value(normal_value_mask, rel_err, self.rtol)
        abs_err_ratio = check_small_value(self.abs_bench, self.both_finite_mask, small_value_atol)
        print(abs_err_ratio, rel_err_ratio, inf_nan_error_ratio)

        # self.compare_column.inf_nan_error_ratio = inf_nan_error_ratio
        # self.compare_column.rel_err_ratio = rel_err_ratio
        # self.compare_column.abs_err_ratio = abs_err_ratio
        self.update_acc_result(
            self.compare_column,
            inf_nan_error_ratio=inf_nan_error_ratio,
            rel_err_ratio=rel_err_ratio,
            abs_err_ratio=abs_err_ratio
        )
        # return acc_result

# bench_output = torch.rand(1,2)
# device_output = torch.rand(1,2)
# bench_output = bench_output.cpu().numpy()
# device_output = device_output.cpu().numpy()
# dtype = torch.float16
# bench = AbsolutethdCompare(bench_output, device_output, dtype)
# result=bench.compute_with_golden()
# print(result.rel_err_ratio)
