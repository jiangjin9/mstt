from unittest import TestCase
from unittest.mock import Mock, patch, DEFAULT
import torch
from atat.pytorch.service import Service
from atat.pytorch.hook_module.api_registry import api_register
from atat.pytorch.debugger.debugger_config import DebuggerConfig
from atat.pytorch.functional.data_collector import DataWriter


class MyModel(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.linear = torch.nn.Linear(10, 10)
        self.relu = torch.nn.ReLU()

    def forward(self, x):
        return self.relu(self.linear(x))


class SampleModel(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.linear = torch.nn.Linear(10, 10)
        self.model = MyModel()

    def forward(self, x):
        return self.linear(self.model(x))


class TestService(TestCase):
    def setUp(self):
        config = DebuggerConfig(common_config=Mock(rank=None, step=None, seed=1234, is_deterministic=False),
                                dump_path="./dump_path", task="statistics",
                                task_config=Mock(md5=False), level="L1")
        self.service_api = Service(config)
        config = DebuggerConfig(common_config=Mock(rank=None, step=None, seed=1234, is_deterministic=False),
                                dump_path="./dump_path", task="statistics",
                                task_config=Mock(md5=False), level="mix")
        self.model = SampleModel()
        self.service_L1 = Service(config)

    def test_start_when_level_is_mix(self):
        x = torch.randn(10, 10)
        self.service_L1.start(self.model)
        y = self.model(x).sum()

    @patch.multiple(api_register, initialize_hook=DEFAULT, api_modularity=DEFAULT)
    def test_start_when_level_is_API(self, initialize_hook: Mock, api_modularity: Mock):
        self.service_api.start(None)
        initialize_hook.assert_called_once()
        api_modularity.assert_called_once()

    @patch.multiple(DataWriter, write_json=DEFAULT, initialize_json_file=DEFAULT)
    def test_stop_when_level_is_API(self, write_json, initialize_json_file):
        dump_file_path = Mock()
        other_file_path = Mock()
        self.service_api.collect_data.update_dump_paths(dump_file_path, other_file_path, other_file_path, other_file_path)
        self.service_api.stop()
        initialize_json_file.assert_called_once()
        write_json.assert_called_once()

