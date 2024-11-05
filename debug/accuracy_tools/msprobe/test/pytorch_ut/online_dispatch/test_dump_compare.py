# Copyright (c) 2024-2024 Huawei Technologies Co., Ltd.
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

import unittest
import torch
import json
import os
import threading
from pathlib import Path
from unittest.mock import Mock, patch
import pandas as pd

from msprobe.core.common.const import CompareConst
from msprobe.pytorch.online_dispatch.dump_compare import support_basic_type, dump_data, dispatch_workflow, get_torch_func



class TestDumpCompare(unittest.TestCase):
    def setUp(self):
        self.summary_path = "summary.json"
        Path(self.summary_path).touch()
        self.data = {CompareConst.NPU_NAME: 1,
                    CompareConst.BENCH_NAME: 1,
                    CompareConst.NPU_DTYPE: 1,
                    CompareConst.BENCH_DTYPE: 11,
                    CompareConst.NPU_SHAPE: 1,
                    CompareConst.BENCH_SHAPE: 1,
                    CompareConst.NPU_MAX: 1,
                    CompareConst.NPU_MIN: 1,
                    CompareConst.NPU_MEAN: 1,
                    CompareConst.BENCH_MAX: 1,
                    CompareConst.BENCH_MIN: 1,
                    CompareConst.BENCH_MEAN: 1,
                    CompareConst.COSINE: 1,
                    CompareConst.MAX_ABS_ERR: 1,
                    CompareConst.MAX_RELATIVE_ERR: 1,
                    CompareConst.ACCURACY: 1,
                    CompareConst.ERROR_MESSAGE: 1}
        self.data_gt = {CompareConst.NPU_NAME: 1,
                    CompareConst.BENCH_NAME: 1,
                    CompareConst.NPU_DTYPE: 1,
                    CompareConst.BENCH_DTYPE: 11,
                    CompareConst.NPU_SHAPE: 1,
                    CompareConst.BENCH_SHAPE: 1,
                    CompareConst.NPU_MAX: 1,
                    CompareConst.NPU_MIN: 1,
                    CompareConst.NPU_MEAN: 1,
                    CompareConst.BENCH_MAX: 1,
                    CompareConst.BENCH_MIN: 1,
                    CompareConst.BENCH_MEAN: 1,
                    CompareConst.COSINE: 1,
                    CompareConst.MAX_ABS_ERR: 1,
                    CompareConst.MAX_RELATIVE_ERR: 1,
                    CompareConst.ACCURACY: 1,
                    CompareConst.STACK: 2,
                    CompareConst.ERROR_MESSAGE: 1}

    def tearDown(self):
        if os.path.exists(self.summary_path):
            os.remove(self.summary_path)

    def test_support_basic_type_should_return_true_when_is_instance(self):
        self.assertTrue(support_basic_type(2.3))

    def test_support_basic_type_should_return_false_when_isnot_instance(self):
        self.assertFalse(support_basic_type("abcde"))

    @patch('msprobe.pytorch.online_dispatch.dump_compare.dump_data')
    def test_dispatch_workflow_should_dump_when_flag_is_True(self,mock_dump_data):
        mock_run_param = Mock()
        mock_run_param.aten_api="aten_api"
        mock_run_param.single_api_index="single_api_index"
        mock_run_param.root_npu_path=""
        mock_data_info = Mock()
        mock_data_info.cpu_args=None
        mock_data_info.cpu_kwargs=[]

        mock_run_param.dump_flag=True
        mock_run_param.api_index = 1
        mock_data_info.all_summary=[1]

        dispatch_workflow(mock_run_param, mock_data_info)
        mock_dump_data.assert_called()

    @patch('msprobe.pytorch.online_dispatch.dump_compare.dump_data')
    def test_dispatch_workflow_should_not_dump_when_flag_is_false(self,mock_dump_data):
        mock_run_param = Mock()
        mock_run_param.aten_api="aten_api"
        mock_run_param.single_api_index="single_api_index"
        mock_run_param.root_npu_path=""
        mock_data_info = Mock()
        mock_data_info.cpu_args=None
        mock_data_info.cpu_kwargs=[]

        mock_run_param.dump_flag=False
        mock_run_param.auto_dump_flag=False
        mock_run_param.api_index = 1
        mock_data_info.all_summary=[1]

        dispatch_workflow(mock_run_param, mock_data_info)
        mock_dump_data.assert_not_called()

    def test_get_torch_func_should_return_None_when_outside_input(self):
        mock_run_param = Mock()
        mock_run_param.func_namespace="new_attr1"
        mock_run_param.aten_api="new_attr2"
        mock_run_param.aten_api_overload_name="new_attr3"
        self.assertIsNone(get_torch_func(mock_run_param))
