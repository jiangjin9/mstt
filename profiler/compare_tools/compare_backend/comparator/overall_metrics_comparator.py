from typing import Dict, Any

from typing_extensions import List

from compare_backend.comparator.base_comparator import BaseComparator
from compare_backend.compare_bean.profiling_info import ProfilingInfo
from compare_backend.utils.constant import Constant


class OverallMetricsComparator(BaseComparator):
    def __init__(self, origin_data: Dict, bean: Any):
        super().__init__(origin_data, bean)
        self._row_style = bean.ROW_STYLE

    @property
    def base_info(self):
        return self._origin_data.get(Constant.BASE_DATA)

    @property
    def comp_info(self):
        return self._origin_data.get(Constant.COMPARISON_DATA)

    def _cal_sum(self,
                 base_info_times: List[float], base_info_nums: List[int],
                 comp_info_times: List[float], comp_info_nums: List[int],
                 ):
        data_sum = [
            sum(base_info_times),
            0,
            sum(base_info_nums),
            sum(comp_info_times),
            0,
            sum(comp_info_nums),
            0, 0
        ]
        data_sum[2] = data_sum[1] / self.base_info.e2e_time
        data_sum[5] = data_sum[4] / self.comp_info.e2e_time
        data_sum[7] = data_sum[4] - self.comp_info.e2e_time
        data_sum[8] = data_sum[4] / data_sum[1] if data_sum[1] != 0 else 0
        return data_sum

    def _get_data(self, row_headers: List[str], time_attrs: List[str], num_attrs: List[str]):
        if len(row_headers) == len(time_attrs) + 1:  # 需要 sum up
            data_sum = row_headers[:1] + self._cal_sum(
                [getattr(self.base_info, a) for a in time_attrs],
                [getattr(self.base_info, a) for a in num_attrs],
                [getattr(self.comp_info, a) for a in time_attrs],
                [getattr(self.comp_info, a) for a in num_attrs],
            )
            row_headers = row_headers[1:]
        else:
            data_sum = []

        data = [
            row_headers,
            [getattr(self.base_info, a) for a in time_attrs],
            [getattr(self.base_info, a) / self.base_info.e2e_time for a in time_attrs],
            [getattr(self.base_info, a) if a else 0 for a in num_attrs],
            [getattr(self.comp_info, a) for a in time_attrs],
            [getattr(self.comp_info, a) / self.comp_info.e2e_time for a in time_attrs],
            [getattr(self.comp_info, a) if a else 0 for a in num_attrs],
        ]
        data = [list(i) for i in zip(*data)]  # 行列转置
        for i in range(len(time_attrs)):
            data[i].append(data[i][4] - data[i][1])
            data[i].append(data[i][4] / data[i][1] if data[i][1] != 0 else 0)
        return [data_sum] + data if data_sum else data

    def _compare(self):

        row_headers = [
            "\tFlash Attention",
            "\t\tFlash Attention (Forward) (Cube)", "\t\tFlash Attention (Backward) (Cube)",
            "\t\tFlash Attention (Forward) (Vector)", "\t\tFlash Attention (Backward) (Vector)",
        ]
        time_attrs = ["fa_time_fwd_cube", "fa_time_bwd_cube", "fa_time_fwd_vector", "fa_time_bwd_vector"]
        num_attrs = ["fa_num_fwd_cube", "fa_num_bwd_cube", "fa_num_fwd_vector", "fa_num_bwd_vector"]
        flash_attention_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tConv",
                       "\t\tConv (Forward) (Cube)", "\t\tConv (Backward) (Cube)",
                       "\t\tConv (Forward) (Vector)", "\t\tConv (Backward) (Vector)", ]
        time_attrs = ["conv_time_fwd_cube", "conv_time_bwd_cube", "conv_time_fwd_vector", "conv_time_bwd_vector"]
        num_attrs = ["conv_num_fwd_cube", "conv_num_bwd_cube", "conv_num_fwd_vector", "conv_num_bwd_vector"]
        conv_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tMatmul", "\t\tMatmul (Cube)", "\t\tMatmul (Vector)"]
        time_attrs = ["matmul_time_cube", "matmul_time_vector"]
        num_attrs = ["matmul_num_cube", "matmul_num_vector"]
        matmul_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tVector", "\t\tVector(trans)", "\t\tVector(no trans)"]
        time_attrs = ["vector_time_trans", "vector_time_notrans"]
        num_attrs = ["vector_num_trans", "vector_num_notrans"]
        vector_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tUncovered Communication Time", "\t\tWait", "\t\tTransmit"]
        time_attrs = ["wait_time", "wait_time"]  # FIXME:
        num_attrs = [None, None]
        uncovered_communication_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tFree Time", "\t\tSDMA", "\t\tFree"]
        time_attrs = ["sdma_time", "scheduling_time"]  # FIXME:
        num_attrs = ["sdma_num", None]
        free_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tSDMA"]
        time_attrs = ["sdma_time"]  # FIXME:
        num_attrs = ["sdma_num"]
        sdma_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tOther"]
        time_attrs = ["other_time"]  # FIXME:
        num_attrs = [None]
        other_data = self._get_data(row_headers, time_attrs, num_attrs)

        row_headers = ["\tE2E Time"]
        time_attrs = ["e2e_time"]  # FIXME:
        num_attrs = [None]
        e2e_data = self._get_data(row_headers, time_attrs, num_attrs)

        computing_data_source = (flash_attention_data, conv_data, matmul_data, vector_data, sdma_data, other_data)
        computing_time_data = ["Computing Time"] + self._cal_sum(
            [s[0][1] for s in computing_data_source],
            [s[0][3] for s in computing_data_source],
            [s[0][4] for s in computing_data_source],
            [s[0][5] for s in computing_data_source],
        )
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
