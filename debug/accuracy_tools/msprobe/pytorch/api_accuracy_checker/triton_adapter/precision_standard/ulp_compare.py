# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.


from collections import namedtuple

import torch

from msprobe.pytorch.api_accuracy_checker.precision_standard.standard_config import StandardConfig
from msprobe.pytorch.api_accuracy_checker.precision_standard.base_standard import BasePrecisionCompare
from msprobe.pytorch.api_accuracy_checker.compare.compare_utils import ApiPrecisionCompareColumn, convert_str_to_float
from msprobe.core.common.const import Const, CompareConst

ULP_ERR_MSG = "ERROR: ULP误差不满足标准\n"
UlpInfNanConsistency = namedtuple('UlpInfNanConsistency',
                                  ['mean_ulp_err_inf_nan_consistency',
                                   'ulp_err_proportion_ratio_inf_nan_consistency'])


class UlpPrecisionCompare(BasePrecisionCompare):
    def __init__(self, input_data):
        super().__init__(input_data)
        self.compare_algorithm = CompareConst.ULP_COMPARE_ALGORITHM_NAME

    @staticmethod
    def _get_fp32_ulp_err_status(mean_ulp_err, ulp_err_proportion):
        mean_ulp_err_threshold, ulp_err_proportion_threshold, _ = StandardConfig.get_ulp_threshold(torch.float32)
        if mean_ulp_err < mean_ulp_err_threshold:
            return CompareConst.PASS, ""
        elif ulp_err_proportion < ulp_err_proportion_threshold:
            return CompareConst.PASS, ""
        return CompareConst.ERROR, ULP_ERR_MSG

    @staticmethod
    def _get_fp16_ulp_err_status(ulp_err_proportion):
        _, ulp_err_proportion_threshold, _ = StandardConfig.get_ulp_threshold(torch.float16)
        if ulp_err_proportion < ulp_err_proportion_threshold:
            return CompareConst.PASS, ""
        return CompareConst.ERROR, ULP_ERR_MSG

    def _compute_mean_ulp_err(self):
        column_name = ApiPrecisionCompareColumn.MEAN_ULP_ERR
        npu_value = self._get_and_convert_values(column_name)
        return npu_value, ""

    def _compute_ulp_err_proportion(self):
        column_name = ApiPrecisionCompareColumn.ULP_ERR_PROPORTION
        npu_value = self._get_and_convert_values(column_name)
        return npu_value

    def _get_status(self, metrics, inf_nan_consistency):
        ulp_inf_nan_consistency = inf_nan_consistency.mean_ulp_err_inf_nan_consistency and \
                                  inf_nan_consistency.ulp_err_proportion_ratio_inf_nan_consistency  

        if not ulp_inf_nan_consistency:
            compare_result = CompareConst.ERROR
            metrics[CompareConst.COMPARE_MESSAGE] = metrics.get(CompareConst.COMPARE_MESSAGE, "") + ULP_ERR_MSG
            metrics.update({CompareConst.COMPARE_RESULT: compare_result})
            return metrics
        
        dtype = self.row_npu.get(ApiPrecisionCompareColumn.DEVICE_DTYPE)
        mean_ulp_err = metrics.get(CompareConst.MEAN_ULP_ERR)
        ulp_err_proportion = metrics.get(CompareConst.ULP_ERR_PROPORTION)

        if dtype == Const.TORCH_FLOAT32:
            status, final_message = self._get_fp32_ulp_err_status(mean_ulp_err, ulp_err_proportion)
        else:
            status, final_message = self._get_fp16_ulp_err_status(ulp_err_proportion)
        metrics[CompareConst.COMPARE_MESSAGE] = metrics.get(CompareConst.COMPARE_MESSAGE, "") + final_message

        status_dict = {
            CompareConst.ULP_ERR_STATUS: status
        }
        compare_result = status
        metrics.update(status_dict)
        metrics.update({CompareConst.COMPARE_RESULT: compare_result})
        return metrics

    def _compute_ratio(self):
        compare_message = ""
        mean_ulp_err, mean_ulp_err_message = self._compute_mean_ulp_err()
        compare_message += mean_ulp_err_message
        npu_ulp_err_proportion = self._compute_ulp_err_proportion()

        metrics = {
            CompareConst.MEAN_ULP_ERR: mean_ulp_err,
            CompareConst.ULP_ERR_PROPORTION: npu_ulp_err_proportion,
            CompareConst.COMPARE_MESSAGE: compare_message
        }
        return metrics, UlpInfNanConsistency(True, True)

    def _get_and_convert_values(self, column_name):
        npu_value = self.row_npu.get(column_name)
        if npu_value is None:
            raise ValueError(f"value for column '{column_name}' is None.")
        npu_value = convert_str_to_float(npu_value)
        return npu_value


def record_ulp_compare_result(input_data):
    us = UlpPrecisionCompare(input_data)
    compare_result = us.compare()
    return compare_result
