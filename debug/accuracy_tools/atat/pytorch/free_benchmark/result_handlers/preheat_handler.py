from typing import Any

import torch
import math
from atat.pytorch.free_benchmark import print_info_log_rank_0, print_error_log_rank_0
from atat.pytorch.free_benchmark.common.constant import ThresholdConfig
from atat.pytorch.free_benchmark.common.enums import DeviceType
from atat.pytorch.free_benchmark.common.params import DataParams, make_unequal_row
from atat.pytorch.free_benchmark.common.utils import Tools
from atat.pytorch.free_benchmark.compare.single_benchmark import SingleCompare
from atat.pytorch.free_benchmark.common.counter import preheat_counter
from atat.pytorch.free_benchmark.result_handlers.base_handler import FuzzHandler
from atat.pytorch.free_benchmark.common.params import HandlerParams


class PreheatHandler(FuzzHandler):

    def __init__(self, params: HandlerParams) -> None:
        super().__init__(params)
        self.pure_name = Tools.get_pure_api_name(self.params.api_name)

    def get_threshold(self, dtype):
        return preheat_counter.get_api_thd(self.pure_name, dtype)

    def _is_take_a_sample(self) -> bool:
        need_sample_set = self._get_need_sample_set()
        curr_called_seq = preheat_counter.get_api_called_time(self.pure_name)
        res = curr_called_seq in need_sample_set
        if res:
            total_count = preheat_counter.get_one_step_used_api(self.pure_name)
            print_info_log_rank_0(
                f"[atat] Free benchmark: preheat sample in step{self.params.step}"
                f"api_name {self.params.api_name}, "
                f"curr_called_seq: {curr_called_seq}/{total_count}"
            )
        return res

    def _get_sample_count_per_step(self, total_count) -> set:
        """
        每一个step中应该采集的样本数
        """
        preheat_step = self.params.preheat_config.get("preheat_step")
        max_sample = self.params.preheat_config.get("max_sample")
        return min(math.ceil(total_count / preheat_step), max_sample)

    def _get_need_sample_set(self):
        """
        需要采集的api集合
        """
        total_count = preheat_counter.one_step_used_api.get(self.pure_name)
        # 每一步样本数
        sample_count_per_step = self._get_sample_count_per_step(total_count)
        need_sample_set = set()
        prehead_step = self.params.preheat_config.get("preheat_step")
        for i in range(1, sample_count_per_step + 1):
            count = (prehead_step * (i - 1) + self.params.step) % total_count
            if count == 0:
                count = total_count
            need_sample_set.add(count)
        return need_sample_set

    def cmp_output_npu_with_preheat(self, data_params: DataParams):
        npu_consistent = True
        max_fuzz_ratio = 0
        try:
            if isinstance(data_params.original_result, torch.Tensor):
                is_consistent, ratio = self.npu_compare(
                    data_params.original_result, data_params.perturbed_result
                )
                npu_consistent = is_consistent
                max_fuzz_ratio = (
                    max_fuzz_ratio if ratio is None else max(max_fuzz_ratio, ratio)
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
                    npu_consistent = npu_consistent and is_consistent
                    max_fuzz_ratio = (
                        max_fuzz_ratio if ratio is None else max(max_fuzz_ratio, ratio)
                    )
                    data_params.is_consistent = (
                        is_consistent and data_params.is_consistent
                    )
                    if not is_consistent and data_params.grad_unequal_flag:
                        self.unequal_rows.append(
                            make_unequal_row(
                                data_params, self.params, ratio=ratio, index=index_
                            )
                        )
        except Exception as e:
            print_error_log_rank_0(
                f"[atat] Free Benchmark: For {self.params.api_name}, "
                f"when campare the result exception raise {e}"
            )
        return npu_consistent, max_fuzz_ratio

    def compare_npu_and_cpu(self, data_params: DataParams):
        args = Tools.convert_device_and_dtype(
            data_params.args, DeviceType.CPU, change_dtype=True
        )
        kwargs = Tools.convert_device_and_dtype(
            data_params.kwargs, DeviceType.CPU, change_dtype=True
        )
        cpu_result = data_params.origin_func(*args, **kwargs)
        return SingleCompare.compare_seq(data_params.origin_result, cpu_result)

    def _need_adjust_threshold(self) -> bool:
        sample_count_per_step = self._get_sample_count_per_step()
        sampled_time = preheat_counter.get_one_step_used_api(self.pure_name)
        res = sampled_time >= sample_count_per_step
        return res

    def _adjust_threshold_for_dtype(self, dtype_str, compare_result):
        con_ratio = [ratio for ratio, is_consistent in compare_result if is_consistent]
        incon_ratio = [
            ratio for ratio, is_consistent in compare_result if not is_consistent
        ]
        old_thd = preheat_counter.get_api_thd(self.pure_name, dtype_str)
        new_thd = old_thd
        # 正例负例都存在
        if con_ratio and incon_ratio:
            if min(incon_ratio) > max(con_ratio):
                new_thd = min(min(incon_ratio), old_thd)
        elif con_ratio:
            # 存在漏报
            if max(con_ratio) > old_thd:
                new_thd = 1 + ((old_thd - 1) * ThresholdConfig.API_THD_STEP)
            else:
                new_thd = 1 + ((old_thd - 1) / ThresholdConfig.API_THD_STEP)
        else:
            new_thd = min(min(incon_ratio), old_thd)
        if incon_ratio:
            preheat_counter.set_api_preheat(self.pure_name, dtype_str, is_preheat=False)
        return new_thd

    def _adjust_threshold(self):
        for dtype_str, compare_result in preheat_counter.preheat_record[
            self.pure_name
        ].items():
            new_thd = self._adjust_threshold_for_dtype(dtype_str, compare_result)
            threshold = self._get_default_threshold(
                preheat_counter.dtype_map.get(dtype_str)
            )
            preheat_counter.update_api_thd(
                self, self.pure_name, dtype_str, new_thd, threshold
            )

    def preheat(self, max_fuzz_ratio, cpu_consistent, first_dtype):
        preheat_counter.add_api_sampled_time(self.pure_name)
        # 存储当前step所有输出比值和对应npu\cpu比对结果
        preheat_counter.update_preheat_record(
            self.params.step,
            self.pure_name,
            first_dtype,
            (max_fuzz_ratio, cpu_consistent),
        )
        if self._need_adjust_threshold():
            self._adjust_threshold()

    def handle(self, data_params: DataParams) -> Any:

        if not data_params.grad_unequal_flag:
            data_params.grad_unequal_flag = True
            data_params.is_consistent = False
            return data_params.original_result
        if self.params.step == 0:
            return data_params.original_result

        preheat_counter.add_api_called_time(self.pure_name)

        if not self._is_take_a_sample():
            return data_params.original_result
        if isinstance(data_params.perturbed_result, bool) or not Tools.is_float_tensor(
            data_params.perturbed_result
        ):
            return data_params.original_result

        # 如果当前api,step需要预热
        npu_consistent, max_fuzz_ratio = self.cmp_output_npu_with_preheat(data_params)
        data_params.is_consistent = npu_consistent
        try:
            cpu_consistent = self.compare_npu_and_cpu(data_params)
        except Exception as e:
            print_error_log_rank_0(
                f"[atat] Free Benchmark: For {self.params.api_name}, "
                f"when campare to cpu exception raise {e}"
            )
        first_dtype = Tools.get_first_tensor_dtype(data_params.perturbed_result)
        if preheat_counter.get_api_preheat(self.pure_name, str(first_dtype)):
            self.preheat(max_fuzz_ratio, cpu_consistent, first_dtype)

        return data_params.original_result
