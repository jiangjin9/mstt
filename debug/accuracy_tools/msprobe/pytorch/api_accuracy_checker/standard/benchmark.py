import torch
import numpy as np

from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseCompare, BaseConfig
from msprobe.pytorch.api_accuracy_checker.standard.result import AccResult
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import get_abs_bench_with_eps, get_small_value_mask, \
    get_finite_and_infinite_mask, get_abs_err, get_small_value_err_ratio, get_rel_err, get_rmse, get_error_balance, \
    get_max_rel_err, get_mean_rel_err
class BenchmarkStandard(BaseConfig):
    max_re_rtol = 10
    avg_re_rtol = 2
    rmse_rtol = 2
    small_ae_rtol = 2

    def __init__(self):
        pass

    def update_threshold(self, **kwargs):
        pass


class BenchmarkCompare(BaseCompare):

    def __init__(self, bench_output, device_output, dtype=None):
        self.bench_output = bench_output
        self.device_output = device_output
        self.dtype = dtype
        
        self.standard = BenchmarkStandard()

    def update(self, **kwargs):
        
        self.standard.update_threshold(**kwargs)
    
    def stat_small_value_err_ratio(self, small_value_mask, abs_err_greater_mask):
        return get_small_value_err_ratio(small_value_mask, abs_err_greater_mask)
    
    def stat_rel_er(self, abs_err, abs_bench_with_eps, small_value_mask, inf_nan_mask):
        return get_rel_err(abs_err, abs_bench_with_eps, small_value_mask, inf_nan_mask)
    
    def stat_rmse(self, abs_err, small_value_mask):
        return get_rmse(abs_err, small_value_mask)
    
    def stat_error_balance(self):
        return get_error_balance(self.bench_output, self.device_output)
    
    def stat_max_rel_err(self, rel_err):
        return get_max_rel_err(rel_err)
    
    def stat_mean_rel_err(self, rel_err):
        return get_mean_rel_err(rel_err)

    def compute_with_golden(self):
        acc_result = AccResult()
        small_value, small_value_atol = self.get_threshold()

        abs_bench, abs_bench_with_eps = self.stat_abs_bench_with_eps()

        both_finite_mask, inf_nan_mask = self.stat_finite_and_infinite_mask()
        small_value_mask = self.stat_small_value_mask(abs_bench, both_finite_mask, small_value)

        abs_err = self.stat_abs_error()

        rel_err = self.stat_rel_er(abs_err, abs_bench_with_eps, small_value_mask, inf_nan_mask)

        # if rel_err.size == 0:
        #     return CompareConst.ERROR, compare_column, "Relative error result list is empty."
        if rel_err.size == 0:
            acc_result.update(rel_err_size=rel_err.size)
            return acc_result
        abs_err_greater_mask = np.greater(abs_err, small_value_atol)
        small_value_err_ratio = self.stat_small_value_err_ratio(small_value_mask, abs_err_greater_mask)
        rmse = self.stat_rmse(abs_err, np.logical_or(inf_nan_mask, small_value_mask))
        eb = self.stat_error_balance()
        max_rel_error = self.stat_max_rel_err(rel_err)
        mean_rel_error = self.stat_mean_rel_err(rel_err)
        
        acc_result.update(
            small_value_err_ratio=small_value_err_ratio,
            max_rel_error=max_rel_error,
            mean_rel_error=mean_rel_error,
            rmse=rmse,
            error_balance=eb
        )
        return acc_result


bench_output = torch.rand(1,2)
device_output = torch.rand(1,2)
bench_output = bench_output.cpu().numpy()
device_output = device_output.cpu().numpy()
dtype = torch.float32
bench = BenchmarkCompare(bench_output, device_output, dtype)
acc_result = bench.compute_with_golden()
print(acc_result.max_rel_error)