import torch
import numpy as np

from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseCompare, BaseConfig
from msprobe.pytorch.api_accuracy_checker.standard.result import AccResult
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import get_small_value_err_ratio, get_rel_err, get_rmse, \
    get_error_balance, get_max_rel_err, get_mean_rel_err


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

    def __init__(self, bench_output, device_output, compare_column, dtype=None):
        self.bench_output = bench_output
        self.device_output = device_output
        if not isinstance(bench_output, np.ndarray) or not isinstance(device_output, np.ndarray):
            raise TypeError("The input should be numpy array")
        self.compare_column = compare_column
        self.dtype = dtype
        self.abs_bench, self.abs_bench_with_eps = self.stat_abs_bench_with_eps()
        self.both_finite_mask, self.inf_nan_mask = self.stat_finite_and_infinite_mask()
        self.abs_err = self.stat_abs_error()
        self.small_value, self.small_value_atol = self.get_small_value_threshold()
        self.small_value_mask = self.stat_small_value_mask(self.abs_bench, self.both_finite_mask, self.small_value)
        
        # self.standard = BenchmarkStandard()

    # def update(self, **kwargs):
        
    #     self.standard.update_threshold(**kwargs)
    def get_abs_err_greater_mask(self, small_value_atol):
        abs_err_greater_mask = np.greater(self.abs_err, small_value_atol)
        return abs_err_greater_mask
    
    def compute_rel_err(self):
        rel_err = get_rel_err(self.abs_err, self.abs_bench_with_eps, self.small_value_mask, self.inf_nan_mask)
        return rel_err, rel_err.size

    def compute_with_golden(self):


        rel_err, _ = self.compute_rel_err()

        abs_err_greater_mask = self.get_abs_err_greater_mask(self.small_value_atol)
        small_value_err_ratio = get_small_value_err_ratio(self.small_value_mask, abs_err_greater_mask)
        rmse = get_rmse(self.abs_err, np.logical_or(self.inf_nan_mask, self.small_value_mask))
        eb = get_error_balance(self.bench_output, self.device_output)
        max_rel_error = get_max_rel_err(rel_err)
        mean_rel_error = get_mean_rel_err(rel_err)
        
        self.update_acc_result(
            self.compare_column,
            small_value_err_ratio=small_value_err_ratio,
            max_rel_error=max_rel_error,
            mean_rel_error=mean_rel_error,
            rmse=rmse,
            eb=eb
        )



# bench_output = torch.rand(1,2)
# device_output = torch.rand(1,2)
# bench_output = bench_output.cpu().numpy()
# device_output = device_output.cpu().numpy()
# dtype = torch.float32
# bench = BenchmarkCompare(bench_output, device_output, dtype)
# acc_result = bench.compute_with_golden()
# print(acc_result.max_rel_error)