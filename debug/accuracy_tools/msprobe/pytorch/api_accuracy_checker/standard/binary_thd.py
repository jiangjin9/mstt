import numpy as np
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import compare_bool_tensor
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseCompare

class BinaryCompare(BaseCompare):

    def __init__(self, bench_output, device_output, compare_column):
        self.bench_output = bench_output
        self.device_output = device_output
        if not isinstance(bench_output, np.ndarray) or not isinstance(device_output, np.ndarray):
            raise TypeError("The input should be numpy array")
        self.compare_column = compare_column


    def compute_metrics(self):
        error_rate, _, _ = compare_bool_tensor(self.bench_output, self.device_output)
        self.record_compare_result(
            self.compare_column,
            error_rate=error_rate
        )
