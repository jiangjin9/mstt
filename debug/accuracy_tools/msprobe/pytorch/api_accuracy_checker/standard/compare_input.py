


class PrecisionCompareInput:
    def __init__(self, api_name, npu_precision, gpu_precision, compare_column):
        self.api_name = api_name
        self.npu_precision = npu_precision
        self.gpu_precision = gpu_precision
        self.compare_column = compare_column
        