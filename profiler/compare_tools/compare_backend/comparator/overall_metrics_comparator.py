from typing import Dict, Any

from typing_extensions import List

from compare_backend.comparator.base_comparator import BaseComparator
from compare_backend.compare_bean.profiling_info import ProfilingInfo
from compare_backend.utils.constant import Constant


class OverallMetricsComparator(BaseComparator):
    def __init__(self, origin_data: Dict, bean: Any):
        super().__init__(origin_data, bean)
        self._row_style = bean.ROW_STYLE

    @staticmethod
    def _get_data(base_info: ProfilingInfo, comp_info: ProfilingInfo, row_headers: List[str], time_attrs: List[str],
                  num_attrs: List[str]):
        data_sum = [
            row_headers[0],
            sum(getattr(base_info, a) for a in time_attrs),
            0,
            sum(getattr(base_info, a) if a else 0 for a in num_attrs),
            sum(getattr(comp_info, a) for a in time_attrs),
            0,
            sum(getattr(comp_info, a) if a else 0 for a in num_attrs),
            0,
            0
        ]

        data_sum[2] = data_sum[1] / base_info.e2e_time
        data_sum[5] = data_sum[4] / comp_info.e2e_time
        data_sum[7] = data_sum[4] - comp_info.e2e_time
        data_sum[8] = data_sum[4] / data_sum[1] if data_sum[1] != 0 else 0

        if len(row_headers) == len(time_attrs):  # 不需要sum up的场景
            return [data_sum]

        data = [
            row_headers[1:],
            [getattr(base_info, a) for a in time_attrs],
            [getattr(base_info, a) / base_info.e2e_time for a in time_attrs],
            [getattr(base_info, a) if a else 0 for a in num_attrs],
            [getattr(comp_info, a) for a in time_attrs],
            [getattr(comp_info, a) / comp_info.e2e_time for a in time_attrs],
            [getattr(comp_info, a) if a else 0 for a in num_attrs],
        ]
        data = [list(i) for i in zip(*data)]  # 行列转置
        for i in range(len(time_attrs)):
            data[i].append(data[i][4] - data[i][1])
            data[i].append(data[i][4] / data[i][1] if data[i][1] != 0 else 0)
        return [data_sum] + data

    def _compare(self):
        base_info: ProfilingInfo = self._origin_data.get(Constant.BASE_DATA)
        comp_info: ProfilingInfo = self._origin_data.get(Constant.COMPARISON_DATA)

        row_headers = [
            "\tFlash Attention",
            "\t\tFlash Attention (Forward)(Cube)", "\t\tFlash Attention (Backward)(Cube)",
            "\t\tFlash Attention (Forward)(Vector)", "\t\tFlash Attention (Backward)(Vector)",
        ]
        time_attrs = ["fa_time_fwd_cube", "fa_time_fwd_cube", "fa_time_bwd_vector", "fa_time_bwd_vector"]
        num_attrs = ["fa_num_fwd_cube", "fa_num_fwd_cube", "fa_num_bwd_vector", "fa_num_bwd_vector"]
        flash_attention_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tConv",
                       "\t\tConv (Forward)(Cube)", "\t\tConv (Backward)(Cube)",
                       "\t\tConv (Forward)(Vector)", "\t\tConv (Backward)(Vector)", ]
        time_attrs = ["conv_time_fwd_cube", "conv_time_fwd_cube", "conv_time_bwd_vector", "conv_time_bwd_vector"]
        num_attrs = ["conv_num_fwd_cube", "conv_num_fwd_cube", "conv_num_bwd_vector", "conv_num_bwd_vector"]
        conv_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tMatmul", "\t\tMatmul(Cube)", "\t\tMatmul(Vector)"]
        time_attrs = ["matmul_time_cube", "matmul_time_vector"]
        num_attrs = ["matmul_num_cube", "matmul_num_vector"]
        matmul_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tVector", "\t\tVector(trans)", "\t\tVector(no trans)"]
        time_attrs = ["vector_time_trans", "vector_time_notrans"]
        num_attrs = ["vector_num_trans", "vector_num_notrans"]
        vector_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tUncovered Communication Time", "\t\tWait", "\t\tTransmit"]
        time_attrs = ["wait_time", "wait_time"]  # FIXME:
        num_attrs = [None, None]
        uncovered_communication_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tFree Time", "\t\tSDMA", "\t\tFree"]
        time_attrs = ["sdma_time", "scheduling_time"]  # FIXME:
        num_attrs = ["sdma_num", None]
        free_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tSDMA"]
        time_attrs = ["sdma_time"]  # FIXME:
        num_attrs = ["sdma_num"]
        sdma_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tOther"]
        time_attrs = ["other_time"]  # FIXME:
        num_attrs = [None]
        other_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        row_headers = ["\tE2E Time"]
        time_attrs = ["e2e_time"]  # FIXME:
        num_attrs = [None]
        e2e_data = self._get_data(base_info, comp_info, row_headers, time_attrs, num_attrs)

        computing_data_source = (flash_attention_data, conv_data, matmul_data, vector_data, sdma_data, other_data)
        computing_time_data = [
            "Computing Time",
            sum([s[0][1] for s in computing_data_source]),
            0,
            sum([s[0][3] for s in computing_data_source]),
            sum([s[0][4] for s in computing_data_source]),
            0,
            sum([s[0][5] for s in computing_data_source]),
            0,
            0
        ]
        computing_time_data[2] = computing_time_data[1] / base_info.e2e_time
        computing_time_data[5] = computing_time_data[4] / base_info.e2e_time
        computing_time_data[7] = computing_time_data[4] - computing_time_data[1]
        computing_time_data[8] = computing_time_data[4] / computing_time_data[1]

        self._rows = ([computing_time_data] + flash_attention_data + conv_data + matmul_data +
                      vector_data + sdma_data + other_data + uncovered_communication_data +
                      free_data + e2e_data)

    def generate_data(self) -> Dict:
        self._compare()
        return {self._sheet_name: {
            "headers": self._headers,
            "rows": self._rows,
            "overhead": self._overhead,
            "row_style": self._row_style
        }}
