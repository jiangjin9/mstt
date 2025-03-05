# coding=utf-8
import os
import shutil
import unittest
from unittest.mock import patch, MagicMock

import torch
import numpy as np

from msprobe.core.common.utils import CompareException
from msprobe.core.common.file_utils import FileCheckConst
from msprobe.pytorch.compare.pt_compare import compare, read_pt_data
from msprobe.test.core_ut.compare.test_acc_compare import generate_dump_json, generate_stack_json


base_dir1 = os.path.join(os.path.dirname(os.path.abspath(__file__)), f'test_pt_compare1')
base_dir2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), f'test_pt_compare2')


def generate_bf16_pt(base_dir):
    data_path = os.path.join(base_dir, 'bf16.pt')
    data = torch.tensor([1, 2, 3, 4], dtype=torch.bfloat16)
    torch.save(data, data_path)


def generate_dict_pt(base_dir):
    data_path = os.path.join(base_dir, 'dict.pt')
    torch.save({1: 0}, data_path)


class TestUtilsMethods(unittest.TestCase):

    def setUp(self):
        os.makedirs(base_dir1, mode=0o750, exist_ok=True)
        os.makedirs(base_dir2, mode=0o750, exist_ok=True)

    def tearDown(self):
        if os.path.exists(base_dir1):
            shutil.rmtree(base_dir1)
        if os.path.exists(base_dir2):
            shutil.rmtree(base_dir2)

    def test_compare(self):
        generate_dump_json(base_dir2)
        generate_stack_json(base_dir2)

        dump_path = os.path.join(base_dir2, 'dump.json')

        input_param = {
            'npu_json_path': dump_path,
            'bench_json_path': dump_path,
            'is_print_compare_log': True
        }
        output_path = base_dir2

        compare(input_param, output_path)
        output_files = os.listdir(output_path)
        self.assertTrue(any(f.endswith(".xlsx") for f in output_files))

        input_param2 = {
            'npu_json_path': '',
            'bench_json_path': dump_path,
            'is_print_compare_log': True
        }
        with self.assertRaises(CompareException) as context:
            compare(input_param2, output_path)
        self.assertEqual(context.exception.code, 1)


class TestReadPtData(unittest.TestCase):

    @patch('msprobe.core.compare.utils.load_pt')
    @patch('msprobe.core.compare.utils.FileChecker')
    @patch('os.path.join', return_value='/fake/path/to/file.pt')
    def test_read_pt_data(self, mock_os, mock_file_checker, mock_load_pt):
        mock_file_checker.return_value.common_check.return_value = '/fake/path/to/file.pt'

        mock_tensor = MagicMock()
        mock_tensor.detach.return_value = mock_tensor
        mock_tensor.to.return_value = mock_tensor
        mock_tensor.dtype = torch.bfloat16
        mock_tensor.numpy.return_value = np.array([1.0, 2.0, 3.0])
        mock_load_pt.return_value = mock_tensor

        result = read_pt_data('/fake/dir', 'file_name.pt')

        mock_file_checker.assert_called_once_with('/fake/path/to/file.pt', FileCheckConst.FILE, FileCheckConst.READ_ABLE, FileCheckConst.PT_SUFFIX, False)
        mock_load_pt.assert_called_once_with('/fake/path/to/file.pt', to_cpu=True)
        mock_tensor.to.assert_called_once_with(torch.float32)
        self.assertTrue(np.array_equal(result, np.array([1.0, 2.0, 3.0])))

    @patch('os.path.join', return_value='/fake/path/to/file.pt')
    @patch('msprobe.core.compare.utils.FileChecker')
    @patch('msprobe.core.compare.utils.load_pt')
    def test_read_real_data_pt_exception(self, mock_load_pt, mock_file_checker, mock_os):
        mock_file_checker.return_value.common_check.return_value = '/fake/path/to/file.pt'

        mock_load_pt.side_effect = RuntimeError("Test Error")

        with self.assertRaises(CompareException):
            read_pt_data('/fake/dir', 'file_name.pt')
