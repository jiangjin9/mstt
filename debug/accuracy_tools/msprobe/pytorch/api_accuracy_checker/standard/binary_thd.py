import numpy as np
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import compare_bool_tensor
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BaseCompare

class BinaryCompare(BaseCompare):

    def __init__(self, bench_output, device_output, compare_column):
        super(BinaryCompare, self).__init__(bench_output, device_output, compare_column)

    def compute_metrics(self):
        error_rate, _, _ = compare_bool_tensor(self.bench_output, self.device_output)
        metrics = {
            "error_rate": error_rate
        }
        return metrics

