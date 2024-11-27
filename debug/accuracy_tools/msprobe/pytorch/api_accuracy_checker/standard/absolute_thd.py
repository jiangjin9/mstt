import torch
import numpy as np

from msprobe.pytorch.api_accuracy_checker.compare.algorithm import check_inf_nan_value, check_norm_value, \
    check_small_value
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseConfig, BaseCompare
from msprobe.pytorch.api_accuracy_checker.standard.result import AccResult
from msprobe.pytorch.api_accuracy_checker.compare.compare_column import CompareColumn


class AbsolutethdCompare(BaseCompare):
    def __init__(self, bench_output, device_output, compare_column, dtype=None):
        super(AbsolutethdCompare, self).__init__(bench_output, device_output, compare_column, dtype)


    def pre_compare(self):
        self.abs_bench, self.abs_bench_with_eps = self.stat_abs_bench_with_eps()
        self.both_finite_mask, self.inf_nan_mask = self.stat_finite_and_infinite_mask()
        self.rtol = self.get_rtol()
        self.rel_err = self.get_rel_err(self.abs_bench_with_eps)
        self.small_value, self.small_value_atol = self.get_small_value_threshold()
        self.small_value_mask = self.stat_small_value_mask(self.abs_bench, self.both_finite_mask, self.small_value)
        self.normal_value_mask = self.get_normal_value_mask(self.small_value_mask)
    def get_rtol(self):
        return BaseConfig.get_rtol(self.dtype)

    def get_rel_err(self, abs_bench_with_eps):
        abs_err = self.stat_abs_error()
        rel_err = abs_err / abs_bench_with_eps
        return rel_err

    def get_normal_value_mask(self, small_value_mask):
        return np.logical_and(self.both_finite_mask, np.logical_not(small_value_mask))

    def compute_metrics(self):

        inf_nan_error_ratio = check_inf_nan_value(self.inf_nan_mask, self.bench_output, self.device_output, self.dtype,
                                                  self.rtol)
        rel_err_ratio = check_norm_value(self.normal_value_mask, self.rel_err, self.rtol)
        abs_err_ratio = check_small_value(self.abs_bench, self.both_finite_mask, self.small_value_atol)
        print(abs_err_ratio, rel_err_ratio, inf_nan_error_ratio)
        metrics = {
            "inf_nan_error_ratio": inf_nan_error_ratio,
            "rel_err_ratio": rel_err_ratio,
            "abs_err_ratio": abs_err_ratio
        }
        return metrics


# compare_column = CompareColumn()
# bench_output = torch.rand(1,2)
# device_output = torch.rand(1,2)
# bench_output = bench_output.cpu().numpy()
# device_output = device_output.cpu().numpy()
# dtype = torch.float16
# bench = AbsolutethdCompare(bench_output, device_output,compare_column, dtype)
# bench.compute_metrics()
# print(result.rel_err_ratio)
