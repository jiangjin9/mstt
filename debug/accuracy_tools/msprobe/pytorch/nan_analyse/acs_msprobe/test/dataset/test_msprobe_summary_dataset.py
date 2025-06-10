# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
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

import pytest
import os
import json
from unittest.mock import patch
from acs_msprobe.dataset.msprobe_summary_dataset import (
    SummaryDumpDataset,
    SummaryStackDataset,
    ProcessGroupMonitor
)
from acs_msprobe.dataset.process_group_dataset import ProcessGroup, SummaryItem
from acs_msprobe.tools import const as constant


# Test ProcessGroupMonitor
def test_process_group_monitor_collect():
    monitor = ProcessGroupMonitor("torch.distributed.ProcessGroup")
    meta_info = {
        "type": "torch.distributed.ProcessGroup",
        "global_ranks": [0, 1, 2, 3],
        "group_id": 281471037097008
    }
    api_info = {"rank": 0, "api_name": "test_api"}
    monitor.collect(meta_info, api_info)
    assert "group" in api_info
    assert isinstance(api_info["group"], ProcessGroup)


# Test SummaryDumpDataset
def test_summary_dump_dataset_from_args_valid():
    with patch('os.path.exists', return_value=True):
        dataset = SummaryDumpDataset.from_args(input_path="/valid/path", framework="pytorch")
        assert isinstance(dataset, SummaryDumpDataset)
        assert dataset.framework == "pytorch"


def test_summary_dump_dataset_from_args_invalid_path():
    with patch('os.path.exists', return_value=False):
        with pytest.raises(TypeError):
            SummaryDumpDataset.from_args(input_path="/invalid/path", framework="pytorch")


def test_summary_dump_dataset_from_args_unsupported_framework():
    with patch('os.path.exists', return_value=True):
        with pytest.raises(ValueError):
            SummaryDumpDataset.from_args(input_path="/valid/path", framework="tensorflow")


def test_summary_dump_dataset_parse_all_ranks(tmp_path):
    # Setup test directory structure
    rank_dirs = ["rank0", "rank1"]
    for rank_dir in rank_dirs:
        os.makedirs(tmp_path / rank_dir)

    dataset = SummaryDumpDataset(str(tmp_path), "pytorch")
    dataset.parse_all_ranks()
    assert len(dataset.dataset) == 2


def test_summary_dump_dataset_parse_dict_item():
    dataset = SummaryDumpDataset("/dummy", "pytorch")

    # Test float type
    api_info = {}
    meta_info = {"type": "float", "value": 1.23}
    meta, static = dataset._parse_dict_item(api_info, meta_info)
    assert meta == [constant.DTYPE_CLASS_FLOAT, '[]']
    assert static == [1.23, 1.23, 1.23, 1.23]

    # Test tensor type
    meta_info = {"type": "Tensor", "shape": "[2,2]", "Max": 2, "Min": 1, "Mean": 1.5, "Norm": 1.8}
    meta, static = dataset._parse_dict_item(api_info, meta_info)
    assert meta == ["Tensor", "[2,2]"]
    assert static == [2, 1, 1.5, 1.8]


def test_summary_dump_dataset_parse_list_object():
    dataset = SummaryDumpDataset("/dummy", "pytorch")
    api_info = {"rank": 0}
    api_name = "test_api"
    meta_list = [{"type": "float", "value": 1.23}, None]
    result = dataset._parse_list_object(api_info, api_name, meta_list)
    assert len(result) == 1
    assert result[0][0] == "test_api"
    assert result[0][3] == [1.23, 1.23, 1.23, 1.23]


# Test SummaryStackDataset
def test_summary_stack_dataset_query(tmp_path):
    # Setup test data
    stack_data = {"api1": "stack1", "api2": "stack2"}
    os.makedirs(tmp_path / "rank0")
    with open(tmp_path / "rank0" / constant.API_STACK_JSON_FILE_NAME, 'w') as f:
        json.dump(stack_data, f)

    dataset = SummaryStackDataset(str(tmp_path))
    result = dataset.query(0, "api1")
    assert result == "stack1"
    assert 0 in dataset.ranks


def test_summary_stack_dataset_query_missing_file(tmp_path):
    dataset = SummaryStackDataset(str(tmp_path))
    result = dataset.query(0, "api1")
    assert result is None
