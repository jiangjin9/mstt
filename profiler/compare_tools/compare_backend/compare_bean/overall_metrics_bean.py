from typing import List

from compare_backend.utils.constant import Constant
from compare_backend.utils.excel_config import ExcelConfig


class OverallMetricsBean:
    TABLE_NAME = Constant.OVERALL_METRICS_TABLE
    HEADERS = ExcelConfig.HEADERS.get(TABLE_NAME)
    OVERHEAD = ExcelConfig.OVERHEAD.get(TABLE_NAME)
    ROW_STYLE = ExcelConfig.ROW_STYLE.get(TABLE_NAME)

    def __init__(self, name: str, base_data: List, comparison_data: List):
        self._name = name
        self._base_info = OverallMetricsInfo(base_data)
        self._comparison = OverallMetricsInfo(comparison_data)

class OverallMetricsInfo:
    def __init__(self, data_list: List):
        self._data_list = data_list