import unittest
from unittest.mock import patch

from msprobe.core.common.exceptions import MsprobeException
from msprobe.pytorch.debugger.debugger_config import DebuggerConfig


class FakeCommonConfig:
    def __init__(self, task, step, rank, level):
        self.task = task
        self.dump_path = "./"
        self.step = step
        self.rank = rank
        self.level = level
        self.seed = 1234
        self.is_deterministic = False
        self.enable_dataloader = False


class FakeTaskConfig:
    def __init__(self, scope, list_, data_mode, backward_input):
        self.scope = scope
        self.list = list_
        self.data_mode = data_mode
        self.backward_input = backward_input
        self.summary_mode = "statistics"
        self.overflow_nums = 1
        self.fuzz_device = 'npu'
        self.handler_type = 'check'
        self.pert_mode = 'improve_precision'
        self.fuzz_level = 'L1'
        self.fuzz_stage = 'forward'
        self.if_preheat = True
        self.preheat_step = 15
        self.max_sample = 20


class TestDebuggerConfig(unittest.TestCase):
    def setUp(self):
        self.common_config = FakeCommonConfig("tensor", [1], [0], "L2")
        self.task_config = FakeTaskConfig([], [], ["all"], [])

    def test_check_kwargs(self):
        with patch("msprobe.pytorch.debugger.debugger_config.seed_all"):
            debugger_config = DebuggerConfig(self.common_config, self.task_config, "free_benchmark", "./", "L1")
            with self.assertRaises(Exception):
                debugger_config.task = "testcase1"
                debugger_config.check_kwargs()
            debugger_config.task = "free_benchmark"

            with self.assertRaises(Exception):
                debugger_config.level = "L3"
                debugger_config.check_kwargs()
            debugger_config.level = "L1"

            with self.assertRaises(Exception):
                debugger_config.dump_path = ""
                debugger_config.check_kwargs()

    def test_check_model(self):
        with patch("msprobe.pytorch.debugger.debugger_config.seed_all"):
            debugger_config = DebuggerConfig(self.common_config, self.task_config, "statistics", "./", "L0")
            with self.assertRaises(Exception):
                debugger_config.check_model(None)

    def test_check_rank(self):
        with patch("msprobe.pytorch.debugger.debugger_config.seed_all"):
            debugger_config = DebuggerConfig(self.common_config, self.task_config, "free_benchmark", "./", "L1")
            with self.assertRaises(Exception):
                debugger_config.rank = "testcase2"
                debugger_config._check_rank()

            with self.assertRaises(Exception):
                debugger_config.rank = -1
                debugger_config._check_rank()

    def test_check_step(self):
        with patch("msprobe.pytorch.debugger.debugger_config.seed_all"):
            debugger_config = DebuggerConfig(self.common_config, self.task_config, "statistics", "./", "L1")
            with self.assertRaises(Exception):
                debugger_config.step = "testcase3"
                debugger_config._check_step()

            with self.assertRaises(Exception):
                debugger_config.step = -1
                debugger_config._check_step()

    def test_check_kernel_dump(self):
        with patch("msprobe.pytorch.debugger.debugger_config.seed_all"):
            self.task_config.list = ["Tensor.__add__.0.forward"]
            debugger_config = DebuggerConfig(self.common_config, self.task_config, "tensor", "./", "L2")
            with self.assertRaises(MsprobeException):
                debugger_config.task = "statistics"
                debugger_config._check_kernel_dump()
            debugger_config.task = "tensor"

            with self.assertRaises(MsprobeException):
                debugger_config.scope = ["Tensor.__add__.0.forward"]
                debugger_config._check_kernel_dump()
            debugger_config.scope = []

            with self.assertRaises(MsprobeException):
                debugger_config.list = ["Tensor.__add__.0.forward", "Tensor.__add__.1.forward"]
                debugger_config._check_kernel_dump()
            debugger_config.list = ["Tensor.__add__.0.forward"]

            with self.assertRaises(MsprobeException):
                debugger_config.data_mode = ["forward"]
                debugger_config._check_kernel_dump()
            debugger_config.data_mode = ["all"]

            with self.assertRaises(MsprobeException):
                debugger_config.list = ["Tensor.__add__.0.backward"]
                debugger_config.backward_input = []
                debugger_config._check_kernel_dump()

            debugger_config.backward_input = ["./Tensor.__add__.0.backward.input.0.pt"]
            debugger_config._check_kernel_dump()
            self.assertFalse(debugger_config.is_forward_kernel_dump)
            self.assertEqual(debugger_config.list[0], "Tensor.__add__.0.forward")
