from unittest import TestCase
from unittest.mock import Mock, patch, DEFAULT
import torch
from calibrator.service import Service
from calibrator.hook_module.api_registry import api_register
from calibrator.debugger.debugger_config import DebuggerConfig
from calibrator.functional.data_collector import DataWriter

class TestService(TestCase):
    def setUp(self):
        config = DebuggerConfig(dump_path="./dump_path", task="summary", level="API")
        self.service = Service(Mock(), config)

    @patch.multiple(api_register, initialize_hook=DEFAULT, api_modularity=DEFAULT)
    def test_start(self, initialize_hook: Mock, api_modularity: Mock):
        self.service.start()
        # self.assertIsInstance(torch.cat, )
        initialize_hook.assert_called_once()
        api_modularity.assert_called_once()

    @patch.object(DataWriter, "write_json")
    def test_stop(self, write_json):
        dump_file_path = Mock()
        other_file_path = Mock()
        self.service.collect_data.update_dump_paths(dump_file_path, other_file_path, other_file_path, other_file_path)
        self.service.stop()
        write_json.assert_called_once()

    # def test_build_hook