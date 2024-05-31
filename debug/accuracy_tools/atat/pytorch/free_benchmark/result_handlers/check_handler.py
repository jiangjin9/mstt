from typing import Any

import torch
from atat.pytorch.free_benchmark import print_error_log_rank_0
from atat.pytorch.free_benchmark.common.enums import DeviceType
from atat.pytorch.free_benchmark.compare.single_benchmark import SingleCompare
from atat.pytorch.free_benchmark.common.params import DataParams, make_unequal_row
from atat.pytorch.free_benchmark.common.utils import Tools
from atat.pytorch.free_benchmark.result_handlers.base_handler import FuzzHandler


class CheckerHandler(FuzzHandler):
    @staticmethod
    def other_compare(self, data_params: DataParams) -> bool:
        is_consistent = SingleCompare.compare_seq(
                    data_params.original_result, data_params.perturbed_result
                )
        if not is_consistent:
            self.unequal_rows.append(
                make_unequal_row(data_params, self.params)
            )

    def cmp_output_npu(self, data_params: DataParams):
        if isinstance(data_params.original_result, torch.Tensor):
            is_consistent, ratio = self.npu_compare(
                data_params.original_result, data_params.perturbed_result
            )
            data_params.is_consistent = is_consistent and data_params.is_consistent
            if not is_consistent and data_params.grad_unequal_flag:
                self.unequal_rows.append(
                    make_unequal_row(data_params, self.params, ratio=ratio)
                )

        elif isinstance(data_params.original_result, (list, tuple)):
            for index_, origin_item in enumerate(data_params.original_result):
                is_consistent, ratio = self.npu_compare(
                    origin_item, data_params.perturbed_result[index_]
                )
                data_params.is_consistent = is_consistent and data_params.is_consistent
                if not is_consistent and data_params.grad_unequal_flag:
                    self.unequal_rows.append(
                        make_unequal_row(
                            data_params, self.params, ratio=ratio, index=index_
                        )
                    )
        return

    def get_threshold(self, dtype):
        return self._get_default_threshold(dtype)

    def handle(self, data_params: DataParams) -> Any:
        if isinstance(data_params.perturbed_result, bool) or not Tools.is_float_tensor(
            data_params.perturbed_result
        ):
            return data_params.original_result
        try:
            if self.params.fuzz_device == DeviceType.NPU:
                self.cmp_output_npu(data_params)
            else:
                self.other_compare(data_params)
        except Exception as e:
            print_error_log_rank_0(
                f"[atat] Free Benchmark: For {self.params.api_name}, "
                f"when campare the result exception raise {e}"
            )
        return data_params.original_result
