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

import os
import logging
import pytest
from unittest.mock import patch
from acs_msprobe.tools.log import get_log_level


# Mock constants for testing
class MockConstants:
    ADVISOR_LOG_LEVEL = "ADVISOR_LOG_LEVEL"
    DEFAULT_LOG_LEVEL = "INFO"


@pytest.fixture
def mock_constants():
    with patch('debug.accuracy_tools.msprobe.pytorch.nan_analyse.acs_msprobe.tools.log.const', MockConstants()):
        yield


def test_get_log_level_default(mock_constants):
    with patch.dict(os.environ, clear=True):
        assert get_log_level() == "INFO"


def test_get_log_level_valid_env(mock_constants):
    test_cases = [
        ("DEBUG", "DEBUG"),
        ("INFO", "INFO"),
        ("WARNING", "WARNING"),
        ("ERROR", "ERROR"),
        ("CRITICAL", "CRITICAL"),
    ]
    for env_value, expected in test_cases:
        with patch.dict(os.environ, {MockConstants.ADVISOR_LOG_LEVEL: env_value}):
            assert get_log_level() == expected


def test_get_log_level_invalid_env(mock_constants):
    with patch.dict(os.environ, {MockConstants.ADVISOR_LOG_LEVEL: "INVALID"}):
        with pytest.raises(AttributeError) as excinfo:
            get_log_level()
        assert "Invalid log level" in str(excinfo.value)


def test_get_log_level_case_insensitive(mock_constants):
    with patch.dict(os.environ, {MockConstants.ADVISOR_LOG_LEVEL: "debug"}):
        assert get_log_level() == "DEBUG"
