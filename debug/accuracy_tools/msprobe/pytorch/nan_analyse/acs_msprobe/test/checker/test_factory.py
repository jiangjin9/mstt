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
from acs_msprobe.tools.const import COMPUTEENUM
from acs_msprobe.tools.utils import is_distributed_api
from acs_msprobe.pytorch.nan_analyse.acs_msprobe.checker.factory import StaticApiHandlerFactory


# Mock handler classes for testing
class MockHandler1:
    @classmethod
    def handle(cls, *args, **kwargs):
        return "MockHandler1_result"


class MockHandler2:
    @classmethod
    def handle(cls, *args, **kwargs):
        return "MockHandler2_result"


class MockDistributedHandler:
    @classmethod
    def handle(cls, *args, **kwargs):
        return "Distributed_result"


@pytest.fixture(autouse=True)
def reset_factory():
    """Fixture to reset the handler registry before each test"""
    StaticApiHandlerFactory.reset()
    yield
    StaticApiHandlerFactory.reset()


def test_register_single_name():
    """Test registering a handler with default name"""
    StaticApiHandlerFactory.register(MockHandler1)
    assert MockHandler1.__name__ in StaticApiHandlerFactory.handlers
    assert StaticApiHandlerFactory.handlers[MockHandler1.__name__] == MockHandler1


def test_register_with_alias():
    """Test registering a handler with custom alias names"""
    StaticApiHandlerFactory.register(MockHandler2, alias=["alias1", "alias2"])
    assert "alias1" in StaticApiHandlerFactory.handlers
    assert "alias2" in StaticApiHandlerFactory.handlers
    assert StaticApiHandlerFactory.handlers["alias1"] == MockHandler2
    assert StaticApiHandlerFactory.handlers["alias2"] == MockHandler2


def test_create_existing_handler():
    """Test creating an existing handler"""
    StaticApiHandlerFactory.register(MockHandler1)
    result = StaticApiHandlerFactory.create(MockHandler1.__name__, "test_arg")
    assert result == "MockHandler1_result"


def test_create_nonexistent_handler():
    """Test creating a non-existent handler"""
    with pytest.raises(ValueError) as excinfo:
        StaticApiHandlerFactory.create("nonexistent_handler")
    assert "Handler 'nonexistent_handler' not found" in str(excinfo.value)


def test_dispatch_non_distributed_api(monkeypatch):
    """Test dispatch with non-distributed API"""
    monkeypatch.setattr('acs_msprobe.tools.utils.is_distributed_api', lambda x: False)
    StaticApiHandlerFactory.register(MockHandler1, alias=[COMPUTEENUM.NORMAL_INPUT_ABNORMAL_OUTPUT])

    result = StaticApiHandlerFactory.dispatch("some_api")
    assert result == "MockHandler1_result"


def test_dispatch_distributed_api_matching(monkeypatch):
    """Test dispatch with distributed API that matches a handler"""
    monkeypatch.setattr('acs_msprobe.tools.utils.is_distributed_api', lambda x: True)
    StaticApiHandlerFactory.register(MockDistributedHandler, alias=["distributed"])

    result = StaticApiHandlerFactory.dispatch("distributed_api_name")
    assert result == "Distributed_result"


def test_dispatch_distributed_api_no_match(monkeypatch):
    """Test dispatch with distributed API that doesn't match any handler"""
    monkeypatch.setattr('acs_msprobe.tools.utils.is_distributed_api', lambda x: True)
    StaticApiHandlerFactory.register(MockHandler1, alias=["other_key"])

    result = StaticApiHandlerFactory.dispatch("distributed_api_name")
    assert result is None


def test_reset():
    """Test resetting the handler registry"""
    StaticApiHandlerFactory.register(MockHandler1)
    StaticApiHandlerFactory.register(MockHandler2, alias=["alias1"])
    assert len(StaticApiHandlerFactory.handlers) == 2

    StaticApiHandlerFactory.reset()
    assert len(StaticApiHandlerFactory.handlers) == 0
