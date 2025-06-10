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
from unittest.mock import patch
from acs_msprobe.tools.utils import (
    get_current_rank,
    is_int_number,
    safe_divide,
    get_rel_err,
    get_abs_err,
    is_close,
    is_all_close,
    load_variable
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
