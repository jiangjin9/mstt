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
from acs_msprobe.analyzer.anomaly_analyzer.summary_analyzer_factory import SummaryDumpAnalyzerFactory
from acs_msprobe.analyzer.anomaly_analyzer.anomaly_api_analyzer import AnomalyAPIAnalyzer

class TestSummaryDumpAnalyzerFactory:
    def test_create_analyzer_default(self):
        """
        测试默认创建analyzer的情况
        """
        analyzer = SummaryDumpAnalyzerFactory.create_analyzer()
        assert isinstance(analyzer, AnomalyAPIAnalyzer)

    def test_create_analyzer_specified(self):
        """
        测试指定创建analyzer的情况
        """
        analyzer = SummaryDumpAnalyzerFactory.create_analyzer(analyze_method="anomaly_api")
        assert isinstance(analyzer, AnomalyAPIAnalyzer)

    def test_create_analyzer_with_kwargs(self):
        """
        测试创建analyzer时传递额外参数的情况
        """
        analyzer = SummaryDumpAnalyzerFactory.create_analyzer(param1="value1", param2="value2")
        assert isinstance(analyzer, AnomalyAPIAnalyzer)

    def test_create_analyzer_unsupported_method(self):
        """
        测试创建不支持的analyzer类型的情况
        """
        with pytest.raises(ValueError) as excinfo:
            SummaryDumpAnalyzerFactory.create_analyzer(analyze_method="unsupported_method")
        assert "Unsupported analyzer method: unsupported_method" in str(excinfo.value)

    def test_get_analyzer_supported(self):
        """
        测试获取支持的analyzer类
        """
        analyzer_class = SummaryDumpAnalyzerFactory.get_analyzer("anomaly_api")
        assert analyzer_class == AnomalyAPIAnalyzer

    def test_get_analyzer_unsupported(self):
        """
        测试获取不支持的analyzer类
        """
        analyzer_class = SummaryDumpAnalyzerFactory.get_analyzer("unsupported_method")
        assert analyzer_class is None
