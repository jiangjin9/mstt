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

import os
import math
import pytest

from rich.progress import Progress, BarColumn, TextColumn, TimeElapsedColumn, TimeRemainingColumn
from rich.table import Table

from unittest.mock import patch
from acs_msprobe.tools.utils import (
    get_current_rank,
    is_int_number,
    safe_divide,
    get_rel_err,
    get_abs_err,
    is_close,
    is_all_close,
    load_variable,
    get_progress_table_and_progress
)


# Test get_current_rank
def test_get_current_rank():
    # Test string inputs
    assert get_current_rank("rank") == 0
    assert get_current_rank("rank5") == 5
    assert get_current_rank("42") == 42

    # Test integer input
    assert get_current_rank(7) == 7

    # Test invalid input
    with pytest.raises(ValueError):
        get_current_rank(3.14)
    with pytest.raises(ValueError):
        get_current_rank(None)


# Test is_int_number
def test_is_int_number():
    # Valid integer case
    assert is_int_number([[None, "<class 'int'>", "[]", [5, 5, 5, 5]]]) == (True, 5)

    # Invalid cases
    assert is_int_number([[None, "<class 'float'>", "[]", [5, 5, 5, 5]]]) == (False, -1)
    assert is_int_number([[None, "<class 'int'>", "[1]", [5, 5, 5, 5]]]) == (False, -1)
    assert is_int_number([[None, "<class 'int'>", "[]", [1, 2, 3, 4]]]) == (False, -1)

    # Invalid length
    with pytest.raises(ValueError):
        is_int_number([[None, "<class 'int'>", "[]"]])
    with pytest.raises(ValueError):
        is_int_number([[None, "<class 'int'>", "[]", [1, 2, 3, 4, 5]]])


# Test safe_divide
def test_safe_divide():
    assert safe_divide(10, 2) == 5
    assert safe_divide(10, 0) == 0
    assert safe_divide(0, 5) == 0
    assert safe_divide(-10, 2) == -5


# Test get_rel_err
def test_get_rel_err():
    assert get_rel_err(100, 110) == pytest.approx(0.1)
    assert get_rel_err(0, 0) == 0
    assert get_rel_err(1e-10, 2e-10) == pytest.approx(1.0)
    assert get_rel_err(-100, -110) == pytest.approx(0.1)


# Test get_abs_err
def test_get_abs_err():
    assert get_abs_err(100, 110) == 10
    assert get_abs_err(0, 0) == 0
    assert get_abs_err(-100, -110) == 10
    assert get_abs_err(1e-10, 2e-10) == 1e-10


# Test is_close
def test_is_close():
    # Equal values
    assert is_close(100, 100)

    # Close values
    assert is_close(100, 100.00001)

    # Different values
    assert not is_close(100, 200)

    # Special cases
    assert is_close(float('nan'), float('nan'))
    assert is_close(float('inf'), float('inf'))
    assert not is_close(float('inf'), float('-inf'))
    assert not is_close(0, float('nan'))

    # Edge cases
    assert is_close(1e-10, 1.1e-10, rel_tol=0.2)
    assert not is_close(1e-10, 2e-10, rel_tol=0.1)


# Test is_all_close
def test_is_all_close():
    # Equal lists
    assert is_all_close([1, 2, 3], [1, 2, 3])

    # Close lists
    assert is_all_close([1.0, 2.0], [1.00001, 2.00001])

    # Different lists
    assert not is_all_close([1, 2, 3], [1, 2, 4])

    # Special cases
    assert is_all_close([float('nan')], [float('nan')])
    assert not is_all_close([float('nan')], [1.0])
    assert is_all_close([None], [None])
    assert not is_all_close([None], [1])

    # Mixed types
    assert is_all_close([1, "str", True], [1, "str", True])
    assert not is_all_close([1, "str", True], [2, "str", True])

    # Nested lists
    assert is_all_close([[1, 2], [3, 4]], [[1, 2], [3, 4]])
    assert not is_all_close([[1, 2], [3, 4]], [[1, 2], [3, 5]])


# Test load_variable
def test_load_variable():
    # Test with environment variable set
    with patch.dict(os.environ, {"TEST_VAR": "42"}):
        assert load_variable("TEST_VAR", 10, int) == 42

    # Test with default value
    with patch.dict(os.environ, {}, clear=True):
        assert load_variable("TEST_VAR", 10, int) == 10
        assert load_variable("TEST_VAR", "default", str) == "default"
        assert load_variable("TEST_VAR", None, None) is None

    # Test type conversion
    with patch.dict(os.environ, {"TEST_VAR": "3.14"}):
        assert load_variable("TEST_VAR", 0, float) == 3.14
        assert load_variable("TEST_VAR", 0, str) == "3.14"

def test_get_progress_table_and_progress_basic():
    """Test basic functionality with positive integer input"""
    total_len = 10
    title = "Test Progress"

    progress_table, overall_progress, overall_task = get_progress_table_and_progress(total_len, title)

    # Verify progress table structure
    assert isinstance(progress_table, Table)
    assert len(progress_table.rows) == 1

    # Verify progress bar configuration
    assert isinstance(overall_progress, Progress)
    assert len(overall_progress.columns) == 6  # 6 columns in the progress bar
    assert any(isinstance(col, BarColumn) for col in overall_progress.columns)
    assert any(isinstance(col, TimeElapsedColumn) for col in overall_progress.columns)
    assert any(isinstance(col, TimeRemainingColumn) for col in overall_progress.columns)

    # Verify task configuration
    assert overall_task in overall_progress.task_ids
    task = overall_progress.tasks[overall_task]
    assert task.description == f"Total Rank {total_len}"
    assert task.total == total_len


def test_get_progress_table_and_progress_zero_length():
    """Test with zero length input"""
    total_len = 0
    title = "Zero Progress"

    progress_table, overall_progress, overall_task = get_progress_table_and_progress(total_len, title)

    assert overall_progress.tasks[overall_task].total == 0
    assert overall_progress.tasks[overall_task].description == f"Total Rank {total_len}"


def test_get_progress_table_and_progress_large_number():
    """Test with very large number"""
    total_len = 1000000
    title = "Large Progress"

    progress_table, overall_progress, overall_task = get_progress_table_and_progress(total_len, title)

    assert overall_progress.tasks[overall_task].total == total_len
    assert overall_progress.tasks[overall_task].description == f"Total Rank {total_len}"


def test_get_progress_table_and_progress_empty_title():
    """Test with empty title string"""
    total_len = 5
    title = ""

    progress_table, overall_progress, overall_task = get_progress_table_and_progress(total_len, title)

    assert isinstance(progress_table, Table)
    assert len(progress_table.rows) == 1


def test_get_progress_table_and_progress_invalid_input():
    """Test with invalid input types"""
    with pytest.raises(TypeError):
        get_progress_table_and_progress("10", "Test")  # string length

    with pytest.raises(TypeError):
        get_progress_table_and_progress(10, 123)  # numeric title


def test_get_progress_table_and_progress_negative_length():
    """Test with negative length"""
    with pytest.raises(ValueError):
        get_progress_table_and_progress(-5, "Negative Progress")
