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
import torch

from msprobe.pytorch import PrecisionDebugger


class TestPytorchDebuggerSave(TestCase):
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
        with patch("msprobe.pytorch.pt_config.load_json", return_value=statistics_task_json):
            self.debugger = PrecisionDebugger()

    def test_forward_and_backward(self):
        def forward_func(x, y):
            PrecisionDebugger.save(x, "x_tensor")
            return x * y
        x = torch.tensor([1.])
        y = torch.tensor([2.])
        x.requires_grad = True
        y.requires_grad = True
        result_json = {
            "task": "statistics",
            "level": "debug",
            "framework": "pytorch",
            "dump_data_dir": None,
            "data": {
                "x_tensor.0": {
                    "type": "torch.Tensor",
                    "dtype": "torch.float32",
                    "shape": torch.Size([1]),
                    "Max": 1.0,
                    "Min": 1.0,
                    "Mean": 1.0,
                    "Norm": 1.0,
                    "requires_grad": True
                },
                "x_tensor_grad.0": {
                    "type": "torch.Tensor",
                    "dtype": "torch.float32",
                    "shape": torch.Size([1]),
                    "Max": 2.0,
                    "Min": 2.0,
                    "Mean": 2.0,
                    "Norm": 2.0,
                    "requires_grad": False
                }
            }
        }
        loss = forward_func(x, y)
        loss.backward()
        self.assertEqual(self.debugger.service.data_collector.data_writer.cache_debug, result_json)


