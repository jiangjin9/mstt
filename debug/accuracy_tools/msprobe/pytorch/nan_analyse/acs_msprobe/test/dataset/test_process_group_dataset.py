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
import copy
from unittest.mock import patch
from acs_msprobe.dataset.process_group_dataset import (
    ProcessGroup, ProcessGroupCounter, SummaryItem
)


# Test ProcessGroup class
class TestProcessGroup:
    def test_init(self):
        group = ProcessGroup(1, [0, 1, 2])
        assert group.group_id == 1
        assert group.global_ranks == [0, 1, 2]
        assert group.local_order == 0

    def test_eq(self):
        group1 = ProcessGroup(1, [0, 1, 2])
        group2 = ProcessGroup(1, [0, 1, 2])
        group3 = ProcessGroup(2, [0, 1, 2])
        group4 = ProcessGroup(1, [0, 1])

        assert group1 == group2
        assert not (group1 == group3)
        assert not (group1 == group4)

    def test_update_local_order(self):
        group = ProcessGroup(1, [0, 1, 2])
        group.update_local_order(5)
        assert group.local_order == 5


# Test ProcessGroupCounter class
class TestProcessGroupCounter:
    def test_init(self):
        counter = ProcessGroupCounter()
        assert counter.rank == -1
        assert counter.group_mapping == {}

    def test_update_new_rank(self):
        counter = ProcessGroupCounter()
        group = ProcessGroup(1, [0, 1, 2])
        counter.update(group, 0, "dist_func")
        assert counter.rank == 0
        assert len(counter.group_mapping) == 1

    def test_update_existing_rank(self):
        counter = ProcessGroupCounter()
        group = ProcessGroup(1, [0, 1, 2])
        counter.update(group, 0, "dist_func")
        counter.update(group, 0, "dist_func")
        assert counter.group_mapping["dist_func-0-1-2-1"] == 2


# Test SummaryItem class
class TestSummaryItem:
    @pytest.fixture
    def sample_item(self):
        return SummaryItem(
            api_name="test_api",
            line=10,
            group=ProcessGroup(1, [0, 1, 2]),
            rank=0,
            stack_info="stack",
            input_list=[("input1", 1, 2, 3.0)],
            output=[("output1", 1, 2, 3.0)]
        )

    def test_init(self, sample_item):
        assert sample_item.api_name == "test_api"
        assert sample_item.line == 10
        assert sample_item.group.group_id == 1
        assert sample_item.rank == 0
        assert sample_item.stack_info == "stack"
        assert sample_item.input == [("input1", 1, 2, 3.0)]
        assert sample_item.output == [("output1", 1, 2, 3.0)]

    def test_is_empty(self):
        empty_item = SummaryItem(None, None)
        assert empty_item.is_empty()
        assert not sample_item.is_empty()

    def test_is_distributed_api(self):
        dist_item = SummaryItem("distributed_api", 1)
        non_dist_item = SummaryItem("regular_api", 1)
        assert dist_item.is_distributed_api()
        assert not non_dist_item.is_distributed_api()

    def test_get(self, sample_item):
        assert sample_item.get("api_name") == "test_api"
        assert sample_item.get("nonexistent", "default") == "default"

    def test_eq(self, sample_item):
        same_item = SummaryItem(
            api_name="test_api",
            line=10,
            input_list=[("input1", 1, 2, 3.0)],
            output=[("output1", 1, 2, 3.0)]
        )
        diff_item1 = SummaryItem(
            api_name="different_api",
            line=10,
            input_list=[("input1", 1, 2, 3.0)],
            output=[("output1", 1, 2, 3.0)]
        )
        diff_item2 = SummaryItem(
            api_name="test_api",
            line=10,
            input_list=[("input1", 1, 2, 4.0)],
            output=[("output1", 1, 2, 3.0)]
        )

        assert sample_item == same_item
        assert not (sample_item == diff_item1)
        assert not (sample_item == diff_item2)

    @patch('acs_msprobe.tools.utils.is_all_close', return_value=True)
    def test_is_equivalent(self, mock_is_all_close, sample_item):
        other_item = copy.deepcopy(sample_item)
        assert sample_item.is_equivalent(other_item)
        mock_is_all_close.assert_called()

    def test_check_different_item(self, sample_item):
        bench = [("item1", 1, 2, 3.0)]
        candidate1 = [("item1", 1, 2, 3.0)]
        candidate2 = [("item1", 1, 2, 4.0)]

        assert sample_item.check_different_item(bench, candidate1) == -1
        assert sample_item.check_different_item(bench, candidate2) == 0

    def test_partial_compare(self, sample_item):
        compare_func = sample_item.partial_compare()
        assert callable(compare_func)

    def test_is_match(self, sample_item):
        matching_item = SummaryItem(
            api_name="test_api",
            line=10,
            input_list=[("input1", 1, 2, 3.0)],
            output=[("output1", 1, 2, 3.0)]
        )
        non_matching_item = SummaryItem(
            api_name="test_api",
            line=10,
            input_list=[("input1", 1, 3, 3.0)],
            output=[("output1", 1, 2, 3.0)]
        )

        assert sample_item.is_match(matching_item)
        assert not sample_item.is_match(non_matching_item)

    @patch('acs_msprobe.tools.utils.get_current_rank', return_value=0)
    def test_broadcast_handler(self, mock_get_rank):
        item = SummaryItem(
            api_name="broadcast_api",
            line=1,
            rank=0,
            input_list=[("input1", 1, 2, 3.0), 0]
        )
        processed_item = SummaryItem.broadcast_handler(item)
        assert processed_item.input == [("input1", 1, 2, 3.0), 0]

    @patch('acs_msprobe.tools.utils.get_current_rank', return_value=1)
    def test_scatter_handler(self, mock_get_rank):
        item = SummaryItem(
            api_name="scatter_api",
            line=1,
            rank=1,
            input_list=[("input1", 1, 2, 3.0), ("input2", 1, 2, 3.0), 0]
        )
        processed_item = SummaryItem.scatter_handler(item)
        assert processed_item.input == []

    def test_repr(self, sample_item):
        repr_str = repr(sample_item)
        assert "test_api" in repr_str
        assert "10" in repr_str
        assert "input1" in repr_str
        assert "output1" in repr_str
