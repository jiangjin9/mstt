import torch
import numpy as np

from msprobe.pytorch.api_accuracy_checker.compare.algorithm import check_inf_nan_value, check_norm_value, \
    check_small_value
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseConfig, BaseCompare
from msprobe.pytorch.api_accuracy_checker.standard.result import AccResult

class AbolutethdConfig(BaseConfig):
    rtol = {
        torch.float16: 1e-3,
        torch.bfloat16: 4e-3,
        torch.float32: 1e-6
    }


class AbsolutethdCompare(BaseCompare):
    def __init__(self, bench_output, device_output, dtype=None):
        self.bench_output = bench_output
        self.device_output = device_output
        self.dtype = dtype

        self.standard = AbolutethdConfig()

    def get_threshold(self):
        small_value, small_value_atol = super().get_threshold()

        rtol = self.standard.rtol.get(self.dtype, 1e-6)

        return small_value, small_value_atol, rtol
    
    def stat_inf_nan_value(self, inf_nan_mask, rtol):
        return check_inf_nan_value(inf_nan_mask, self.bench_output, self.device_output, self.dtype, rtol)
    
    def stat_norm_value(self, normal_value_mask, rel_err, rtol):
        return check_norm_value(normal_value_mask, rel_err, rtol)
    
    def stat_small_value(self, abs_bench, both_finite_mask, small_value):
        return check_small_value(abs_bench, both_finite_mask, small_value)
    
    def compute_with_golden(self):
        acc_result = AccResult()

        abs_bench, abs_bench_with_eps = self.stat_abs_bench_with_eps()
        abs_err = self.stat_abs_error()
        rel_err = abs_err / abs_bench_with_eps
        both_finite_mask, inf_nan_mask = self.stat_finite_and_infinite_mask()
        small_value, small_value_atol, rtol = self.get_threshold()
        # print(small_value, small_value_atol, rotl)
        small_value_mask = self.stat_small_value_mask(abs_bench, both_finite_mask, small_value)
        normal_value_mask = np.logical_and(both_finite_mask, np.logical_not(small_value_mask))
        inf_nan_error_ratio = self.stat_inf_nan_value(inf_nan_mask, rtol)
        rel_err_ratio = self.stat_norm_value(normal_value_mask, rel_err, rtol)
        abs_err_ratio = self.stat_small_value(abs_err, small_value_mask, small_value_atol)
        acc_result.update(
            inf_nan_error_ratio=inf_nan_error_ratio,
            rel_err_ratio=rel_err_ratio,
            abs_err_ratio=abs_err_ratio
        )
        return acc_result

bench_output = torch.rand(1,2)
device_output = torch.rand(1,2)
bench_output = bench_output.cpu().numpy()
device_output = device_output.cpu().numpy()
dtype = torch.float16
bench = AbsolutethdCompare(bench_output, device_output, dtype)
bench.compute_with_golden()
