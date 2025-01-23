# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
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
from unittest import TestCase
from unittest.mock import patch
import mindspore

from msprobe.mindspore import PrecisionDebugger



class TestDebuggerSave(TestCase):
    def setUp(self):
        statistics_task_json = {
            "task": "statistics",
            "dump_path": "./dump_path",
            "rank": [],
            "step": [],
            "level": "debug",
            "enable_dataloader": False,
            "statistics": {
                "scope": [],
                "list":[],
                "data_mode": ["all"],
                "summary_mode": "statistics"
            }
        }
        with patch("msprobe.core.common.utils.load_json", return_value=statistics_task_json):
            debugger = PrecisionDebugger()
    def test_simple_case():
        def forward_func(x, y):
            PrecisionDebugger.save(x, "x_tensor")
            PrecisionDebugger.save(y, "y_tensor")
            return x * y
        x = mindspore.Tensor([1.])
        y = mindspore.Tensor([2.])
        result_json = {}
        with patch("msprobe.core.common.utils.save_json") as mock_save_json:
            forward_func(x, y)
            mock_save_json.assert_called_once_with("./dump_path", result_json, 1)


