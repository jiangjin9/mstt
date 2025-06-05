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

from msprobe.core.debugger.precision_debugger import BasePrecisionDebugger
from msprobe.mindspore import PrecisionDebugger
from msprobe.core.common_config import CommonConfig
from msprobe.mindspore.ms_config import StatisticsConfig

class TestMindsporeDebuggerSave(TestCase):
    def setUp(self):
        PrecisionDebugger._instance = None
        mindspore.set_context(mode=mindspore.PYNATIVE_MODE)
        statistics_task_json = {
            "task": "statistics",
            "dump_path": "./dump_path",
            "rank": [],
            "step": [],
            "level": "debug",
            "enable_dataloader": False,
            "statistics": {
                "summary_mode": "statistics"
            }
        }
        common_config = CommonConfig(statistics_task_json)
        task_config = StatisticsConfig(statistics_task_json)
        with patch.object(BasePrecisionDebugger, "parse_config_path", return_value=(common_config, task_config)), \
            patch("msprobe.mindspore.debugger.precision_debugger.set_register_backward_hook_functions"):
            self.debugger = PrecisionDebugger()
