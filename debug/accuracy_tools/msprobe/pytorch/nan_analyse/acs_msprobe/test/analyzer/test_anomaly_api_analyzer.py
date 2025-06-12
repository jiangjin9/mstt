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
from unittest.mock import MagicMock, patch
from acs_msprobe.analyzer.anomaly_analyzer.anomaly_api_analyzer import AnomalyAPIAnalyzer
from acs_msprobe.dataset.msprobe_summary_dataset import SummaryStackDataset, SummaryItem
from acs_msprobe.result.analyzer_result import ResultCollector


class TestAnomalyAPIAnalyzer:
    @pytest.fixture
    def mock_dataset(self):
        dataset = MagicMock()
        dataset.dataset = {
            0: [{"api_name": "test.api1"}, {"api_name": "test.api2"}],
            1: None,  # Test empty rank
            2: [{"api_name": "test.api3.backward"}]  # Test backward api
        }
        return dataset

    @pytest.fixture
    def mock_stack_dataset(self):
        stack_dataset = MagicMock(spec=SummaryStackDataset)
        stack_dataset.query.return_value = "stack_info"
        return stack_dataset

    @pytest.fixture
    def mock_result_collector(self):
        return MagicMock(spec=ResultCollector)

    def test_analyze_without_stack_dataset(self, mock_dataset):
        analyzer = AnomalyAPIAnalyzer(mock_dataset)

        with patch('acs_msprobe.checker.factory.StaticApiHandlerFactory.dispatch') as mock_dispatch:
            mock_dispatch.return_value = "test_result"
            analyzer.analyze()

            assert mock_dispatch.call_count == 3  # Called for each api except None
            assert analyzer.analyzer_result.add.call_count == 3

    def test_analyze_with_stack_dataset(self, mock_dataset, mock_stack_dataset):
        analyzer = AnomalyAPIAnalyzer(mock_dataset, mock_stack_dataset)

        with patch('acs_msprobe.checker.factory.StaticApiHandlerFactory.dispatch') as mock_dispatch:
            mock_dispatch.return_value = MagicMock()
            analyzer.analyze()

            # Verify backward api is converted to forward
            mock_stack_dataset.query.assert_called_with(2, "test.api3.forward")
            assert analyzer.analyzer_result.add.call_count == 2  # Only 2 unique apis

    def test_analyze_with_empty_dataset(self):
        empty_dataset = MagicMock()
        empty_dataset.dataset = {}
        analyzer = AnomalyAPIAnalyzer(empty_dataset)

        analyzer.analyze()
        assert analyzer.analyzer_result.add.call_count == 0

    def test_analyze_with_duplicate_apis(self, mock_dataset, mock_stack_dataset):
        mock_dataset.dataset = {
            0: [{"api_name": "test.api"}, {"api_name": "test.api"}]
        }
        analyzer = AnomalyAPIAnalyzer(mock_dataset, mock_stack_dataset)

        with patch('acs_msprobe.checker.factory.StaticApiHandlerFactory.dispatch') as mock_dispatch:
            mock_dispatch.return_value = MagicMock()
            analyzer.analyze()

            assert analyzer.analyzer_result.add.call_count == 1  # Only one unique api

    def test_analyze_with_no_result(self, mock_dataset):
        analyzer = AnomalyAPIAnalyzer(mock_dataset)

        with patch('acs_msprobe.checker.factory.StaticApiHandlerFactory.dispatch') as mock_dispatch:
            mock_dispatch.return_value = None
            analyzer.analyze()

            assert analyzer.analyzer_result.add.call_count == 0