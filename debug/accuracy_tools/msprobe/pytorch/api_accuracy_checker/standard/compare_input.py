import numpy as np

class CompareInput:
    def __init__(self, bench_output, device_output, compare_column, dtype=None, rel_err_orign=None):
        self.bench_output = bench_output
        self.device_output = device_output
        if not isinstance(bench_output, np.ndarray) or not isinstance(device_output, np.ndarray):
            raise TypeError("The input should be numpy array")
        self.compare_column = compare_column
        self.dtype = dtype
        self.rel_err_orign = rel_err_orign

class AccResult:
    small_value_err_ratio = None
    rmse = None
    eb = None
    max_rel_error = None
    mean_rel_error = None
    rel_error_size = None
    inf_nan_error_ratio = None
    rel_err_ratio = None
    abs_err_ratio = None
    rel_err_size = None
    max_ulp_error = None
    mean_ulp_error = None
    ulp_error_proportion = None


    def update(self, **kwargs):
        for key, value in kwargs.items():
            if value is None:
                continue
            setattr(self, key, value)
    
    @classmethod
    def get_attribute(cls, instance, attribute_name):
        """
        Class method to get the value of an attribute from an instance.
        
        Args:
            instance (AccResult): The instance from which to get the attribute.
            attribute_name (str): The name of the attribute to get.
        
        Returns:
            The value of the attribute if it exists, otherwise None.
        """
        return getattr(instance, attribute_name, None)
    