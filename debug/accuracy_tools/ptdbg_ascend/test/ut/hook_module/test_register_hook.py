import os
import unittest
from unittest.mock import patch, MagicMock

from ptdbg_ascend.src.python.ptdbg_ascend.common.file_check_util import FileCheckException
from ptdbg_ascend.src.python.ptdbg_ascend.common.utils import CompareException
from ptdbg_ascend.src.python.ptdbg_ascend.hook_module import register_hook
from ptdbg_ascend.src.python.ptdbg_ascend.dump.dump import acc_cmp_dump
from ptdbg_ascend.src.python.ptdbg_ascend.overflow_check import overflow_check
from ptdbg_ascend.src.python.ptdbg_ascend.overflow_check.utils import OverFlowUtil


class TestRegisterHook(unittest.TestCase):

    def setUp(self):
        self.model = MagicMock()
        self.hook = acc_cmp_dump

    def test_clear_overflow(self):
        wrapped_func = register_hook.add_clear_overflow(self.model, os.getpid())
        with patch('ptdbg_ascend.src.python.ptdbg_ascend.hook_module.register_hook.clear_overflow_npu') \
                as mock_clear_overflow:
            wrapped_func()
            mock_clear_overflow.assert_called_once()

    def test_register_hook(self):
        with patch('ptdbg_ascend.src.python.ptdbg_ascend.hook_module.register_hook.register_hook_core') as mock_core:
            register_hook.register_hook(self.model, self.hook)
            mock_core.assert_called_once()

    @patch('ptdbg_ascend.src.python.ptdbg_ascend.hook_module.register_hook.make_dump_dirs')
    def test_register_hook_core(self, mock_make_dump_dirs):
        with self.assertRaises(CompareException):
            register_hook.register_hook_core(overflow_check, model=self.model)
        with self.assertRaises(CompareException):
            register_hook.register_hook_core(self.hook, model=self.model)
        with patch('ptdbg_ascend.src.python.ptdbg_ascend.hook_module.register_hook.remove_dropout') as remove_dropout:
            register_hook.register_hook_core(self.hook)
            remove_dropout.assert_called_once()

    def test_init_overflow_nums(self):
        register_hook.init_overflow_nums(1)
        self.assertEqual(OverFlowUtil.overflow_nums, 1)
        register_hook.init_overflow_nums(-1)
        self.assertEqual(OverFlowUtil.overflow_nums, -1)
        with self.assertRaises(CompareException):
            register_hook.init_overflow_nums(0)
        with self.assertRaises(CompareException):
            register_hook.init_overflow_nums(-10)
        with self.assertRaises(CompareException):
            register_hook.init_overflow_nums('-1')

    def test_check_register_hook(self):
        with self.assertRaises(CompareException):
            register_hook.check_register_hook(self.model)
        with self.assertRaises(CompareException):
            register_hook.check_register_hook(self.hook, mock='')
        register_hook.check_register_hook(self.hook, dump_mode='api')

    def test_init_dump_config(self):
        with self.assertRaises(CompareException):
            register_hook.init_dump_config({'dump_mode': 'xxx'})
        with self.assertRaises(CompareException):
            register_hook.init_dump_config({'dump_mode': 'acl'})
        with self.assertRaises(FileCheckException):
            register_hook.init_dump_config({'dump_mode': 'acl', 'dump_config': '/home/xxx/'})
        with self.assertRaises(CompareException):
            register_hook.init_dump_config({'dump_mode': 'acl', 'dump_config': './test_register_hook.py'})
        register_hook.init_dump_config({'dump_mode': 'api'})
