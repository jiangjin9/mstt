# Copyright (c) 2025, Huawei Technologies Co., Ltd.
# All rights reserved.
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
from unittest.mock import MagicMock, patch, mock_open, call
import os
import stat
import warnings
import tempfile
import shutil
import pandas as pd
import numpy as np

from msprof_analyze.cluster_analyse.cluster_kernels_analysis.cluster_prof_info_analysis import (
    FormDataProcessor, ViewInfoManager, OpSummaryAnalyzerBase, TimeToCsvAnalyzer,
    StatisticalInfoToHtmlAnalyzer, DeliverableGenerator, MAX_READ_FILE_BYTES
)


class TestFormDataProcessor(unittest.TestCase):
    temp_dir = os.path.join(os.path.dirname(__file__), 'DT_CLUSTER_PREPROCESS')
    
    def setUp(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
        os.makedirs(self.temp_dir, exist_ok=True)
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch('pathlib.Path.rglob')
    def test_init(self, mock_rglob):
        mock_rglob.return_value = [MagicMock()]
        processor = FormDataProcessor('test_path', 'test_form')
        self.assertEqual(processor.form_name, 'test_form')

    @patch('pathlib.Path.rglob')
    def test_get_files_with_prefix_recursive(self, mock_rglob):
        mock_file = MagicMock()
        mock_rglob.return_value = [mock_file]
        result = FormDataProcessor.get_files_with_prefix_recursive('test_path', 'test_str')
        self.assertEqual(len(result), 1)
        
    @patch('pathlib.Path.rglob')
    def test_get_files_with_prefix_recursive_no_files(self, mock_rglob):
        mock_rglob.return_value = []
        with self.assertRaises(RuntimeError) as context:
            FormDataProcessor.get_files_with_prefix_recursive('test_path', 'test_str')
        self.assertIn("Didn't find any file", str(context.exception))

    @patch('pandas.read_csv')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_path_readable')
    @patch('pathlib.Path.rglob')
    def test_read_summary_data_missing_columns(self, mock_rglob, mock_check_readable, mock_check_size, mock_read_csv):
        test_file = os.path.join(self.temp_dir, 'device_0', 'node1', 'op_summary_1.csv')
        os.makedirs(os.path.dirname(test_file), exist_ok=True)
        mock_rglob.return_value = [test_file]
        
        test_data = pd.DataFrame({
            'Op Name': ['conv2d'],
            'Task Duration(us)': [100]
        })
        mock_read_csv.return_value = test_data
        
        processor = FormDataProcessor(self.temp_dir, 'op_summary*.csv')
        columns_to_keep = ['Op Name', 'Input Shapes', 'Task Duration(us)']
        result = processor.read_summary_data(columns_to_keep)
        
        self.assertTrue(result.empty)

    @patch('pandas.read_csv')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_path_readable')
    @patch('pathlib.Path.rglob')
    def test_read_summary_data(self, mock_rglob, mock_check_readable, mock_check_size, mock_read_csv):
        test_file1 = os.path.join(self.temp_dir, 'device_0', 'node1', 'op_summary_1.csv')
        test_file2 = os.path.join(self.temp_dir, 'mindstudio_profiler_output', 'op_summary_2.csv')
        os.makedirs(os.path.dirname(test_file1), exist_ok=True)
        os.makedirs(os.path.dirname(test_file2), exist_ok=True)
        
        mock_rglob.return_value = [test_file1, test_file2]
        
        test_data = pd.DataFrame({
            'Op Name': ['conv2d'],
            'Input Shapes': ['[1,3,224,224]'],
            'Input Data Types': ['float32'],
            'Output Shapes': ['[1,64,224,224]'],
            'Task Duration(us)': [100]
        })
        mock_read_csv.return_value = test_data
        
        processor = FormDataProcessor(self.temp_dir, 'op_summary*.csv')
        columns_to_keep = ['Op Name', 'Input Shapes', 'Input Data Types', 'Output Shapes', 'Task Duration(us)']
        result = processor.read_summary_data(columns_to_keep)
        
        self.assertEqual(len(result), 1)

    @patch('pandas.read_csv')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_input_file_path')
    @patch('pathlib.Path.rglob')
    def test_read_summary_data_invalid_path(self, mock_rglob, mock_check_readable, mock_check_size, mock_read_csv):
        test_file = os.path.join(self.temp_dir, 'invalid_path', 'op_summary_1.csv')
        os.makedirs(os.path.dirname(test_file), exist_ok=True)
        mock_rglob.return_value = [test_file]
        
        test_data = pd.DataFrame({
            'Op Name': ['conv2d'],
            'Input Shapes': ['[1,3,224,224]'],
            'Input Data Types': ['float32'],
            'Output Shapes': ['[1,64,224,224]'],
            'Task Duration(us)': [100]
        })
        mock_read_csv.return_value = test_data
        
        processor = FormDataProcessor(self.temp_dir, 'op_summary*.csv')
        columns_to_keep = ['Op Name', 'Input Shapes', 'Input Data Types', 'Output Shapes', 'Task Duration(us)']
        result = processor.read_summary_data(columns_to_keep)
        
        self.assertTrue(result.empty)

    @patch('pandas.read_csv')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_input_file_path')
    @patch('pathlib.Path.rglob')
    def test_read_summary_data_invalid_node_path(self, mock_rglob, mock_check_readable, mock_check_size, mock_read_csv):
        test_file = os.path.join(self.temp_dir, 'device_0', 'invalid_node', 'op_summary_1.csv')
        os.makedirs(os.path.dirname(test_file), exist_ok=True)
        mock_rglob.return_value = [test_file]
        
        test_data = pd.DataFrame({
            'Op Name': ['conv2d'],
            'Input Shapes': ['[1,3,224,224]'],
            'Input Data Types': ['float32'],
            'Output Shapes': ['[1,64,224,224]'],
            'Task Duration(us)': [100]
        })
        mock_read_csv.return_value = test_data
        
        processor = FormDataProcessor(self.temp_dir, 'op_summary*.csv')
        columns_to_keep = ['Op Name', 'Input Shapes', 'Input Data Types', 'Output Shapes', 'Task Duration(us)']
        result = processor.read_summary_data(columns_to_keep)
        self.assertTrue(result.empty)

    @patch('pandas.read_csv')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_path_readable')
    @patch('pathlib.Path.rglob')
    def test_get_chip_type_ascend_new(self, mock_rglob, mock_check_readable, mock_check_size, mock_read_csv):
        mock_rglob.return_value = [MagicMock()]
        mock_read_csv.return_value = pd.DataFrame(columns=['aiv_time(us)'])
        processor = FormDataProcessor('test_path', 'test_form')
        result = processor.get_chip_type()
        self.assertEqual(result, 'ASCEND_NEW')

    @patch('pandas.read_csv')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_path_readable')
    @patch('pathlib.Path.rglob')
    def test_get_chip_type_ascend_other(self, mock_rglob, mock_check_readable, mock_check_size, mock_read_csv):
        mock_rglob.return_value = [MagicMock()]
        mock_read_csv.return_value = pd.DataFrame(columns=['aicore_time(us)'])
        processor = FormDataProcessor('test_path', 'test_form')
        result = processor.get_chip_type()
        self.assertEqual(result, 'ASCEND_OTHER')


class TestOpSummaryAnalyzerBase(unittest.TestCase):
    temp_dir = os.path.join(os.path.dirname(__file__), 'DT_CLUSTER_PREPROCESS')

    def setUp(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
        os.makedirs(self.temp_dir, exist_ok=True)
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch.object(PathManager, 'check_path_length')
    @patch.object(PathManager, 'remove_path_safety')
    @patch.object(PathManager, 'check_output_directory_path')
    @patch.object(PathManager, 'make_dir_safety')
    def test_calculate_view_data(self, mock_make_dir, mock_check_output, mock_remove_path, mock_check_length):
        summary_data = pd.DataFrame({
            'Op Name': ['test_op'],
            "Input Shapes": "1",
            "Input Data Types": "Float",
            "Output Shapes": "2",
            'Task Duration(us)': [100],
            "device_id": 1,
            "node_id": 1
        })
        analyzer = OpSummaryAnalyzerBase('ASCEND_NEW', 'TimeToCsvAnalyzer', 'test_dir')
        analyzer.columns_to_view = ['Task Duration(us)']
        analyzer.calculate_fun = ['mean']
        analyzer.attrs_to_group = ['Op Name']
        result = analyzer.calculate_view_data(summary_data)
        self.assertEqual(len(result), 1)


class TestTimeToCsvAnalyzer(unittest.TestCase):
    @patch.object(PathManager, 'check_path_length')
    @patch.object(PathManager, 'remove_path_safety')
    @patch.object(PathManager, 'check_output_directory_path')
    @patch.object(PathManager, 'make_dir_safety')
    def test_generate_deliverable(self, mock_make_dir, mock_check_output, mock_remove_path, mock_check_length):
        analyzer = TimeToCsvAnalyzer('ASCEND_NEW', 'test_dir')
        summary_data = pd.DataFrame({
            'Op Name': ['test_op'],
            "Input Shapes": "1",
            "Input Data Types": "Float",
            "Output Shapes": "2",
            'Task Duration(us)': [100],
            "device_id": 1,
            "node_id": 1
        })
        with patch('pandas.DataFrame.to_csv'), \
             patch("os.chmod") as mock_to_csv:
            result = analyzer.generate_deliverable(summary_data, 1)
            mock_to_csv.assert_called_once()


class TestStatisticalInfoToHtmlAnalyzer(unittest.TestCase):
    temp_dir = os.path.join(os.path.dirname(__file__), 'DT_CLUSTER_PREPROCESS')

    def setUp(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
        os.makedirs(self.temp_dir, exist_ok=True)
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch.object(PathManager, 'check_path_length')
    @patch.object(PathManager, 'remove_path_safety')
    @patch.object(PathManager, 'check_output_directory_path')
    @patch.object(PathManager, 'make_dir_safety')
    def test_get_cal_num(self, mock_make_dir, mock_check_output, mock_remove_path, mock_check_length):
        analyzer = StatisticalInfoToHtmlAnalyzer('ASCEND_NEW', 5, 'test_dir')
        result = analyzer.get_cal_num(10)
        self.assertEqual(result, 2)
        result = analyzer.get_cal_num(16)
        self.assertEqual(result, 2)
        result = analyzer.get_cal_num(17)
        self.assertEqual(result, 1)
        result = analyzer.get_cal_num(20)
        self.assertEqual(result, 1)


class TestDeliverableGenerator(unittest.TestCase):
    @patch('pathlib.Path.rglob')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_input_file_path')
    @patch.object(PathManager, 'check_output_directory_path')
    @patch('pandas.read_csv')
    def test_init(self, mock_pand_read, mock_check_output, mock_check_file, mock_file_size, mock_rglob):
        mock_rglob.return_value = [MagicMock()]
        params = {
            'dir': 'test_dir',
            'type': 'all',
            'top_n': 10
        }
        with patch.object(PathManager, 'input_path_common_check'):
            generator = DeliverableGenerator(params)
            self.assertEqual(len(generator.analyzers), 2)

    def setUp(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
        os.makedirs(self.temp_dir, exist_ok=True)
        
    def tearDown(self):
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir, ignore_errors=True)

    @patch.object(FormDataProcessor, 'get_chip_type')
    @patch('pathlib.Path.rglob')
    @patch.object(PathManager, 'check_file_size')
    @patch.object(PathManager, 'check_input_file_path')
    @patch.object(PathManager, 'check_output_directory_path')
    @patch('pandas.read_csv')
    def test_run(self, mock_pand_read, mock_check_output, mock_check_file, mock_file_size, mock_rglob):
        mock_rglob.return_value = [MagicMock()]
        mock_get_chip_type.return_value = 'ASCEND_NEW'
        
        params = {
            'dir': self.temp_dir,
            'type': 'invalid',
            'top_n': 5
        }
        
        with self.assertWarns(Warning):
            generator = DeliverableGenerator(params)

    @patch.object(FormDataProcessor, 'get_chip_type')
    @patch('pathlib.Path.rglob')
    @patch.object(PathManager, 'input_path_common_check')
    def test_set_columns_to_keep(self, mock_input_check, mock_rglob, mock_get_chip_type):
        mock_rglob.return_value = [MagicMock()]
        mock_get_chip_type.return_value = 'ASCEND_NEW'
        
        params = {
            'dir': self.temp_dir,
            'type': 'all',
            'top_n': 10
        }
        
        generator = DeliverableGenerator(params)
        columns_to_keep = generator.columns_to_keep
        
        self.assertIsInstance(columns_to_keep, list)
        self.assertGreater(len(columns_to_keep), 0)
        self.assertEqual(len(columns_to_keep), len(set(columns_to_keep)))

    @patch.object(FormDataProcessor, 'get_chip_type')
    @patch.object(FormDataProcessor, 'read_summary_data')
    @patch.object(FormDataProcessor, 'get_rank_num')
    @patch('pathlib.Path.rglob')
    @patch.object(PathManager, 'input_path_common_check')
    def test_run_single_analyzer(self, mock_input_check, mock_rglob, mock_get_rank_num, 
                                mock_read_summary, mock_get_chip_type):
        mock_rglob.return_value = [MagicMock()]
        mock_get_chip_type.return_value = 'ASCEND_NEW'
        mock_get_rank_num.return_value = 1
        
        test_data = pd.DataFrame({
            'Op Name': ['conv2d'],
            'Input Shapes': ['[1,3,224,224]'],
            'Input Data Types': ['float32'],
            'Output Shapes': ['[1,64,224,224]'],
            'Task Duration(us)': [100],
            'device_id': ['0'],
            'node_id': [1]
        })
        mock_read_summary.return_value = test_data
        
        params = {
            'dir': self.temp_dir,
            'type': 'csv',
            'top_n': 5
        }
        
        with patch.object(TimeToCsvAnalyzer, 'generate_deliverable') as mock_csv_gen:
            
            generator = DeliverableGenerator(params)
            generator.run()
            mock_csv_gen.assert_called_once_with(test_data, 1)

    @patch.object(FormDataProcessor, 'get_chip_type')
    @patch('pathlib.Path.rglob')
    @patch.object(PathManager, 'input_path_common_check')
    def test_init_with_symlink(self, mock_input_check, mock_rglob, mock_get_chip_type):
        mock_rglob.return_value = [MagicMock()]
        mock_get_chip_type.return_value = 'ASCEND_NEW'
        params = {
            'dir': '/some/symlink/path',
            'type': 'all',
            'top_n': 10
        }
        
        with patch('os.path.islink', return_value=True):
            generator = DeliverableGenerator(params)


if __name__ == '__main__':
    unittest.main()