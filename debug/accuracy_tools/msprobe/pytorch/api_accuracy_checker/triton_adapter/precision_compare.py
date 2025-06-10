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


import torch

from msprobe.pytorch.api_accuracy_checker.precision_standard.absolute_threshold import AbsolutethdCompare
from msprobe.pytorch.api_accuracy_checker.precision_standard.binary_consistency import BinaryCompare
from msprobe.pytorch.api_accuracy_checker.precision_standard.ulp_compare import UlpCompare
from msprobe.pytorch.api_accuracy_checker.precision_standard.thousandth_standard import ThousandthStdCompare
from msprobe.pytorch.api_accuracy_checker.precision_standard.benchmark_compare import BenchmarkCompare
from msprobe.pytorch.api_accuracy_checker.precision_standard.accumulative_error_compare import AccumulativeErrorCompare
from msprobe.pytorch.api_accuracy_checker.compare.algorithm import get_abs_bench_with_eps, get_abs_err, \
    get_rel_err_origin
from msprobe.pytorch.api_accuracy_checker.compare.compare_column import CompareColumn
from msprobe.pytorch.api_accuracy_checker.compare.compare_input import CompareInput
from msprobe.core.common.const import CompareConst

from msprobe.pytorch.api_accuracy_checker.triton_adapter.precision_standard.triton_standard_register import \
    TritonStandardRegister


class Comparator:
    def __init__(self):
        self.registry = self._register_compare_func()

    @staticmethod
    def _absolute_standard_compare(input_data):
        absolute_compare = AbsolutethdCompare(input_data)
        absolute_compare.compare()

    @staticmethod
    def _binary_standard_compare(input_data):
        binary_compare = BinaryCompare(input_data)
        binary_compare.compare()

    @staticmethod
    def _ulp_compare(input_data):
        ulp_compare = UlpCompare(input_data)
        ulp_compare.compare()

    @staticmethod
    def _thousandth_standard_compare(input_data):
        thousandth_compare = ThousandthStdCompare(input_data)
        thousandth_compare.compare()

    @staticmethod
    def _benchmark_compare(input_data):
        benchmark_compare = BenchmarkCompare(input_data)
        benchmark_compare.compare()

    @staticmethod
    def _accumulative_error_compare(input_data):
        accumulative_error_compare = AccumulativeErrorCompare(input_data)
        accumulative_error_compare.compare()

    def perform_comparison(self, api_name, input_data):
        comparison_func = self.registry.get_comparison_function(api_name, None)
        comparison_func(input_data)

    def _register_compare_func(self):
        registry = TritonStandardRegister()
        registry.register(CompareConst.ABSOLUTE_THRESHOLD, self._absolute_standard_compare)
        registry.register(CompareConst.BINARY_CONSISTENCY, self._binary_standard_compare)
        registry.register(CompareConst.ULP_COMPARE, self._ulp_compare)
        registry.register(CompareConst.THOUSANDTH_STANDARD, self._thousandth_standard_compare)
        registry.register(CompareConst.BENCHMARK, self._benchmark_compare)
        registry.register(CompareConst.ACCUMULATIVE_ERROR_COMPARE, self._accumulative_error_compare)
        return registry


def precision_compare(api_name, expected, actual, dtype):
    compare_column = CompareColumn()
    compare_column.bench_type = str(expected.dtype)
    compare_column.npu_type = str(actual.dtype)
    compare_column.shape = tuple(actual.shape)

    # to float32 for numpy without bfloat16
    if dtype == torch.bfloat16:
        expected = expected.to(torch.float32)
        actual = actual.to(torch.float32)

    fx_output = expected.cpu().numpy()  # fx_output and triton_output need to be numpy data
    triton_output = actual.cpu().numpy()

    _, abs_bench_with_eps = get_abs_bench_with_eps(fx_output, dtype)
    abs_err = get_abs_err(fx_output, triton_output)
    rel_err_origin = get_rel_err_origin(abs_err, abs_bench_with_eps)

    input_data = CompareInput(fx_output, triton_output, compare_column, dtype, rel_err_origin)
    comparator = Comparator()
    comparator.perform_comparison(api_name, input_data)
    return compare_column
