import numpy as np
import torch

from msprobe.pytorch.api_accuracy_checker.standard.result import AccResult
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseCompare
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import get_ulp_err
from msprobe.core.common.const import CompareConst

class UlpCompare(BaseCompare):
    def __init__(self, bench_output, device_output, compare_column, dtype=None):
        super(UlpCompare, self).__init__(bench_output, device_output, compare_column, dtype)
    
    def stat_max_ulp_err(self, ulp_err):
        return np.max(ulp_err)
    
    def stat_mean_ulp_err(self, ulp_err):
        return np.mean(ulp_err)
    
    def stat_ulp_error_proportion(self, ulp_err):
        if self.dtype == torch.float32:
            return np.sum(ulp_err > CompareConst.ULP_FLOAT32_THRESHOLD) / self.bench_output.size
        else:
            return np.sum(ulp_err > CompareConst.ULP_FLOAT16_THRESHOLD) / self.bench_output.size
    
    def pre_compare(self):
        self.ulp_err = get_ulp_err(self.bench_output, self.device_output, self.dtype)
    
    def compute_metrics(self):

        max_ulp_error = self.stat_max_ulp_err(self.ulp_err)
        mean_ulp_error = self.stat_mean_ulp_err(self.ulp_err)
        
        ulp_error_proportion = self.stat_ulp_error_proportion(self.ulp_err)
        
        metrics = {
            "max_ulp_error": max_ulp_error,
            "mean_ulp_error": mean_ulp_error,
            "ulp_error_proportion": ulp_error_proportion
        }
        
        return metrics
