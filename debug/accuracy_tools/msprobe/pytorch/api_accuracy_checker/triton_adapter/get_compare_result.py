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


from msprobe.core.common.const import CompareConst
from msprobe.pytorch.api_accuracy_checker.compare.compare_utils import API_PRECISION_COMPARE_UNSUPPORT_LIST, \
    ApiPrecisionCompareColumn
from msprobe.pytorch.api_accuracy_checker.compare.api_precision_compare import record_absolute_threshold_result, \
    record_binary_consistency_result, record_thousandth_threshold_result, record_accumulative_error_compare_result
from msprobe.pytorch.api_accuracy_checker.compare.compare_column import ApiPrecisionOutputColumn

from msprobe.pytorch.api_accuracy_checker.triton_adapter.precision_standard.ulp_compare import record_ulp_compare_result
from msprobe.pytorch.api_accuracy_checker.triton_adapter.precision_standard.triton_standard_register import \
    TritonStandardRegister
from msprobe.pytorch.api_accuracy_checker.triton_adapter.common.compare_input import PrecisionCompareInput


def register_compare_func():
    registry = TritonStandardRegister()
    registry.register(CompareConst.ABSOLUTE_THRESHOLD, record_absolute_threshold_result)
    registry.register(CompareConst.BINARY_CONSISTENCY, record_binary_consistency_result)
    registry.register(CompareConst.ULP_COMPARE, record_ulp_compare_result)
    registry.register(CompareConst.THOUSANDTH_STANDARD, record_thousandth_threshold_result)
    registry.register(CompareConst.ACCUMULATIVE_ERROR_COMPARE, record_accumulative_error_compare_result)
    return registry


def get_api_status(compare_row, api_name, compare_column, registry):
    # compare_row is CompareColumn by run_ut
    # 当前API的输出为空（例如反向过程中requires_grad=False）,跳过比对
    if (compare_row[ApiPrecisionCompareColumn.DEVICE_DTYPE].isspace() or
            compare_row[ApiPrecisionCompareColumn.DEVICE_DTYPE] in API_PRECISION_COMPARE_UNSUPPORT_LIST or
            compare_row[ApiPrecisionCompareColumn.SHAPE] == CompareConst.ZERO_SHAPE):
        compare_column.compare_result = CompareConst.SKIP
        new_status = CompareConst.SKIP
    else:
        compare_column.api_name = api_name
        dtype = compare_row[ApiPrecisionCompareColumn.DEVICE_DTYPE]
        input_data = PrecisionCompareInput(compare_row, dtype, compare_column)
        comparison_func = registry.get_comparison_function(api_name, dtype)
        new_status = comparison_func(input_data)
    return new_status


def get_compare_result(run_ut_column, api_name):
    compare_column = ApiPrecisionOutputColumn()
    registry = register_compare_func()
    status = get_api_status(run_ut_column, api_name, compare_column, registry)
    return status
