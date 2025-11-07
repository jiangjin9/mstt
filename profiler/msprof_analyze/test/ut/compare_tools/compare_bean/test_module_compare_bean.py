# Copyright (c) 2025, Huawei Technologies Co., Ltd. All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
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
from unittest.mock import MagicMock
from msprof_analyze.compare_tools.compare_backend.compare_bean.module_compare_bean import ModuleInfo, OpInfo


class TestModuleInfoAndOpInfo(unittest.TestCase):

    def test_module_info_init(self):
        module = MagicMock()
        module.module_class = ""
        module.module_level = ""
        module.module_name = ""
        module.device_self_dur = 0
        module.device_total_dur = 0
        module.toy_layer_api_list = []
        module.call_stack = ""
        module_info = ModuleInfo(module)
        self.assertEqual(module_info.device_self_time, 0)

    def test_op_info_init(self):
        mock_kernel = MagicMock(device_dur=30, kernel_details="")
        op = MagicMock()
        op.name = "ADD"
        op.kernel_list = [mock_kernel]
        op.call_stack = ""
        op_info = OpInfo(op)
        self.assertEqual(op_info.operator_name, "ADD")