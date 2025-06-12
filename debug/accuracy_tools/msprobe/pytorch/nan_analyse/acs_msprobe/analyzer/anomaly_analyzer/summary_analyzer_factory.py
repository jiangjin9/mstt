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

from acs_msprobe.analyzer.anomaly_analyzer.anomaly_api_analyzer import AnomalyAPIAnalyzer


class SummaryDumpAnalyzerFactory:
    """
    SummaryDumpAnalyzerFactory 用于创建不同类型的SummaryAnalyzer实例
    """
    supported_analyzer = {
        "anomaly_api": AnomalyAPIAnalyzer
    }
    default_analyzer = "anomaly_api"

    @classmethod
    def create_analyzer(cls, **kwargs):
        """
        创建指定类型的SummaryAnalyzer实例
        """
        analyze_mothod = kwargs.pop("analyze_method", cls.default_analyzer)
        if analyze_mothod not in cls.supported_analyzer.keys():
            raise ValueError(f"Unsupported analyzer method: {analyze_mothod}")

        return cls.get_analyzer(analyze_mothod)(**kwargs)

    @classmethod
    def get_analyzer(cls, analyze_method):
        """
        获取指定类型的SummaryAnalyzer类
        """
        return cls.supported_analyzer.get(analyze_method)
