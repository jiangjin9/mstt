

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
    