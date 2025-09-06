import math
import torch
from collections import namedtuple

from msprobe.core.common.const import Const, CompareConst, FileCheckConst
from msprobe.pytorch.api_accuracy_checker.standard.basecompare import BasePrecisionCompare, BaseConfig
from msprobe.pytorch.api_accuracy_checker.compare.compare_utils import ApiPrecisionCompareColumn, convert_str_to_float, check_inf_or_nan, \
    is_inf_or_nan


UlpInfNanConsistency = namedtuple('UlpInfNanConsistency', ['ulp_inf_nan_consistency'])

class ULPStandard(Standard):
    def __init__(self, api_name, npu_precision, gpu_precision):
        self.api_name = api_name
        self.npu_precision = npu_precision
        self.gpu_precision = gpu_precision
        self.mean_ulp_err = 0
        self.ulp_err_proportion = 0
        self.ulp_err_proportion_ratio = 1
        self.ulp_err_status = CompareConst.PASS
        self.compare_message = ""

    def __str__(self):
        return f"{self.api_name}"

    def get_result(self):
        self.mean_ulp_err = convert_str_to_float(self.npu_precision.get(ApiPrecisionCompareColumn.MEAN_ULP_ERR))
        gpu_mean_ulp_err = convert_str_to_float(self.gpu_precision.get(ApiPrecisionCompareColumn.MEAN_ULP_ERR))
        inf_nan_consistency = True
        if is_inf_or_nan(self.mean_ulp_err) or is_inf_or_nan(gpu_mean_ulp_err):
            _, inf_nan_consistency, message = check_inf_or_nan(self.mean_ulp_err, gpu_mean_ulp_err,
                                                                 ApiPrecisionCompareColumn.MEAN_ULP_ERR)
            self.compare_message += message
        self.ulp_err_proportion = convert_str_to_float(
                                                self.npu_precision.get(ApiPrecisionCompareColumn.ULP_ERR_PROPORTION))
        self.ulp_err_proportion_ratio, ulp_inf_nan_consistency, message = self._calc_ratio(
                    ApiPrecisionCompareColumn.ULP_ERR_PROPORTION,
                    self.npu_precision.get(ApiPrecisionCompareColumn.ULP_ERR_PROPORTION),
                    self.gpu_precision.get(ApiPrecisionCompareColumn.ULP_ERR_PROPORTION), 10000.0)
        inf_nan_consistency = inf_nan_consistency and ulp_inf_nan_consistency
        self.compare_message += message
        if inf_nan_consistency:
            self.ulp_err_status = self._get_ulp_status(self.npu_precision.get(ApiPrecisionCompareColumn.DEVICE_DTYPE))
        else:
            self.ulp_err_status = CompareConst.ERROR
    
    def _get_ulp_status(self, dtype):
        if dtype == torch.float32:
            if self.mean_ulp_err < 64:
                return CompareConst.PASS
            elif self.ulp_err_proportion < 0.05:
                return CompareConst.PASS
            elif self.ulp_err_proportion_ratio < 1:
                return CompareConst.PASS
            else:
                self.compare_message += "ERROR: ULP误差不满足标准\n"
                return CompareConst.ERROR
        else:
            if self.ulp_err_proportion < 0.001:
                return CompareConst.PASS
            elif self.ulp_err_proportion_ratio < 1:
                return CompareConst.PASS
            else:
                self.compare_message += "ERROR: ULP误差不满足标准\n"
                return CompareConst.ERROR
            


class ULPStandard():
    def __init__(self, input_data):
        super().__init__(input_data)

    def __str__(self):
        return f"{self.api_name}"
    
    def _compute_ulp_err_proportion_ratio(self):
        column_name = ApiPrecisionCompareColumn.ULP_ERR_PROPORTION
        npu_value, gpu_value = self._get_and_convert_values(column_name)
        if is_inf_or_nan(npu_value) or is_inf_or_nan(gpu_value):
            return check_inf_or_nan(npu_value, gpu_value, column_name)
        else:
            return _calc_ratio(npu_value, gpu_value, 10000.0), True, ""
    
    def _compute_ratio(self):
        ulp_err_proportion_ratio, ulp_inf_nan_consistency, compare_message = self._compute_ulp_err_proportion_ratio()
        metrics = {
            "ulp_err_proportion_ratio": ulp_err_proportion_ratio,
            "compare_message": compare_message
            }
        return metrics, UlpInfNanConsistency(ulp_inf_nan_consistency)
    
    def check_mean_ulp_err(self):
        column_name = ApiPrecisionCompareColumn.MEAN_ULP_ERR
        npu_value, gpu_value = self._get_and_convert_values(column_name)
        if is_inf_or_nan(npu_value) or is_inf_or_nan(gpu_value):
            return check_inf_or_nan(npu_value, gpu_value, column_name)
        else:
            return _, True, ""
        
    def get_status(self, metrics, inf_nan_consistency):
        ulp_inf_nan_consistency = inf_nan_consistency.ulp_inf_nan_consistency
        _, mean_ulp_err_inf_nan_consistency, mean_ulp_err_message = self.check_mean_ulp_err()
        if not mean_ulp_err_inf_nan_consistency:
            metrics['compare_message'] += mean_ulp_err_message
        if not ulp_inf_nan_consistency or not mean_ulp_err_inf_nan_consistency:
            status_dict = {
                "ulp_err_status": CompareConst.ERROR
            }
            return CompareConst.ERROR, status_dict
        
        dtype = self.npu_precision.get(ApiPrecisionCompareColumn.DEVICE_DTYPE)
        if dtype == torch.float32:
            status, final_message = self.get_fp32_ulp_err_status()
        else:
            status, final_message = self.get_fp16_ulp_err_status()
        metrics['compare_message'] += final_message

        status_dict = {
            "ulp_err_status": status
        }
        return status, status_dict

    def get_fp32_ulp_err_status(self):
        compare_message = ""
        mean_ulp_err_threshold, ulp_err_proportion_threshold, ulp_err_proportion_ratio_threshold = BaseConfig.get_ulp_threshold(torch.float32)
        if self.mean_ulp_err < mean_ulp_err_threshold:
            return CompareConst.PASS
        elif self.ulp_err_proportion < ulp_err_proportion_threshold:
            return CompareConst.PASS
        elif self.ulp_err_proportion_ratio < ulp_err_proportion_ratio_threshold:
            return CompareConst.PASS
        else:
            compare_message += "ERROR: ULP误差不满足标准\n"
            return CompareConst.ERROR, compare_message
        
    def get_fp16_ulp_err_status(self):
        compare_message = ""
        _, ulp_err_proportion_threshold, ulp_err_proportion_ratio_threshold = BaseConfig.get_ulp_threshold(torch.float16)
        if self.ulp_err_proportion < ulp_err_proportion_threshold:
            return CompareConst.PASS
        elif self.ulp_err_proportion_ratio < ulp_err_proportion_ratio_threshold:
            return CompareConst.PASS
        else:
            compare_message += "ERROR: ULP误差不满足标准\n"
            return CompareConst.ERROR, compare_message
