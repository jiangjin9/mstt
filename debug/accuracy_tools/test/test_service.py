from unittest import TestCase
from unittest.mock import Mock, patch, DEFAULT
import torch
from calibrator.service import Service
from calibrator.hook_module.api_registry import api_register
from calibrator.debugger.debugger_config import DebuggerConfig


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



    # def test_build_hook