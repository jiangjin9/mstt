# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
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

import pytest
from unittest.mock import patch
from acs_msprobe.dataset.summary_dataset_factory import SummaryDumpDatasetFactory
from acs_msprobe.dataset.msprobe_summary_dataset import SummaryDumpDataset, SummaryStackDataset
from acs_msprobe.tools import const as constant


class TestSummaryDumpDatasetFactory:

    @patch('os.path.exists')
    @patch('os.listdir')
    def test_create_dataset_valid_json(self, mock_listdir, mock_exists):
        """Test creating dataset with valid json input path"""
        # Setup mock
        mock_exists.return_value = True
        mock_listdir.side_effect = [
            ['rank0', 'rank1'],  # First call for data_dir
            [constant.API_DUMP_JSON_FILE_NAME, 'other_file'],  # Second call for rank0
        ]

        # Test
        kwargs = {"input_path": "/valid/path"}
        dump_dataset, stack_dataset = SummaryDumpDatasetFactory.create_dataset(**kwargs)

        # Verify
        assert isinstance(dump_dataset, SummaryDumpDataset)
        assert isinstance(stack_dataset, SummaryStackDataset)
        mock_exists.assert_called_once_with("/valid/path")

    @patch('os.path.exists')
    def test_create_dataset_invalid_path(self, mock_exists):
        """Test creating dataset with invalid input path"""
        # Setup mock
        mock_exists.return_value = False

        # Test and verify
        kwargs = {"input_path": "/invalid/path"}
        with pytest.raises(ValueError, match="Invalid input path: /invalid/path"):
            SummaryDumpDatasetFactory.create_dataset(**kwargs)

    @patch('os.path.exists')
    @patch('os.listdir')
    def test_create_dataset_unsupported_format(self, mock_listdir, mock_exists):
        """Test creating dataset with unsupported format"""
        # Setup mock
        mock_exists.return_value = True
        mock_listdir.side_effect = [
            ['rank0', 'rank1'],  # First call for data_dir
            ['file1', 'file2'],  # Second call for rank0 (no json file)
        ]

        # Test and verify
        kwargs = {"input_path": "/unsupported/path"}
        with pytest.raises(TypeError, match="Unsupported summary dump dataset"):
            SummaryDumpDatasetFactory.create_dataset(**kwargs)

    @patch('os.path.exists')
    @patch('os.listdir')
    def test_is_json_dataset_true(self, mock_listdir, mock_exists):
        """Test _is_json_dataset returns True when json file exists"""
        # Setup mock
        mock_exists.return_value = True
        mock_listdir.side_effect = [
            ['rank0', 'rank1'],
            [constant.API_DUMP_JSON_FILE_NAME, 'other_file'],
        ]

        # Test and verify
        assert SummaryDumpDatasetFactory._is_json_dataset("/test/path") is True

    @patch('os.path.exists')
    @patch('os.listdir')
    def test_is_json_dataset_false(self, mock_listdir, mock_exists):
        """Test _is_json_dataset returns False when no json file exists"""
        # Setup mock
        mock_exists.return_value = True
        mock_listdir.side_effect = [
            ['rank0', 'rank1'],
            ['file1', 'file2'],
        ]

        # Test and verify
        assert SummaryDumpDatasetFactory._is_json_dataset("/test/path") is False