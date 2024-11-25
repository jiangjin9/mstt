
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import compare_bool_tensor

class BinaryCompare:

    def __init__(self, bench_output, device_output):
        self.bench_output = bench_output
        self.device_output = device_output


    def compute_with_golden(self):
        err_rate, _, _ = compare_bool_tensor(self.bench_output, self.device_output)
        return err_rate