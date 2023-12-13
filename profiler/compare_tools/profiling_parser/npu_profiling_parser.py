import os
import sys
from collections import defaultdict
from math import ceil

import pandas as pd

from compare_bean.origin_data_bean.trace_event_bean import TraceEventBean
from profiler.cluster_analyse.common_func.file_manager import FileManager
from profiler.cluster_analyse.common_func.path_manager import PathManager
from profiling_parser.base_profiling_parser import BaseProfilingParser
from utils.constant import Constant
from utils.file_reader import FileReader


class NpuInfoWrapper:
    def __init__(
            self,
            e2e_time: int = 0,
            compute_time: int = 0,
            communication_time: int = 0,
            sdma_time: int = 0,
            sdma_num: int = 0,
            is_cluster: bool = False,
            event_wait_sqe: dict = defaultdict(list),
            ai_core_dict: dict = defaultdict(list),
            event_wait_sqe_res: dict = defaultdict(float),
            ai_core_res: dict = defaultdict(float),
    ):
        self.e2e_time = e2e_time
        self.compute_time = compute_time
        self.communication_time = communication_time
        self.sdma_time = sdma_time
        self.sdma_num = sdma_num
        self.is_cluster = is_cluster
        self.event_wait_sqe = event_wait_sqe
        self.ai_core_dict = ai_core_dict
        self.event_wait_sqe_res = event_wait_sqe_res
        self.ai_core_res = ai_core_res


class NPUProfilingParser(BaseProfilingParser):
    FLASH_ATTENTION = "flashattention"
    ACLNNINPLACE_COPY = "aclnninplacecopy"
    TENSORMOVE = "tensormove"

    def __init__(self, args: any, path_dict: dict):
        super().__init__(args, path_dict)
        self._operator_memory_path = os.path.join(path_dict.get(Constant.ASCEND_OUTPUT_PATH, ""), "operator_memory.csv")
        self._memory_record_path = os.path.join(path_dict.get(Constant.ASCEND_OUTPUT_PATH, ""), "memory_record.csv")
        self._kernel_detail_path = os.path.join(path_dict.get(Constant.ASCEND_OUTPUT_PATH, ""), "kernel_details.csv")
        self._info_json_path = path_dict.get(Constant.INFO_JSON_PATH, "")
        self._trace_events = [TraceEventBean(event) for event in self._trace_events]
        self._comm_task_list = []
        self._comm_list = []
        self._hccl_pid = None
        self._hccl_op_tid_list = []
        self._kernel_pid = None
        self._enqueue_dict = {}
        self._dequeue_data = []
        self._npu_info_wrapper = NpuInfoWrapper()
        self.npu_step_time = 0
        self.parallel_time = 0
        self.aicore_time = 0
        self.min_stream_ts = sys.float_info.max
        self.max_stream_ts = sys.float_info.min
        self._sdma_sqe = defaultdict(float)
        self._sdma_num_cnt = defaultdict(int)
        self._dispatch_func = self._get_dispatch_func()
        self.__filter_meta_id()

    @staticmethod
    def __interval_intersection(cs_event_wait_sqe_list, cs_ai_core_list):
        ans = 0
        i = 0
        j = 0
        while i < len(cs_event_wait_sqe_list) and j < len(cs_ai_core_list):
            lo = max(cs_event_wait_sqe_list[i][0], cs_ai_core_list[j][0])
            hi = min(cs_event_wait_sqe_list[i][1], cs_ai_core_list[j][1])
            if lo <= hi:
                ans += (hi - lo)
            if cs_event_wait_sqe_list[i][1] < cs_ai_core_list[j][1]:
                i += 1
            else:
                j += 1
        return ans

    @classmethod
    def __match_cann_memory_data(cls, dequeue_data: list, ts_time: float):
        if not dequeue_data:
            return None
        right = len(dequeue_data) - 1
        left = 0
        while right > left:
            mid = left + ceil((right - left) / 2)
            if ts_time >= dequeue_data[mid].start_time:
                left = mid
            else:
                right = mid - 1
        end_time = dequeue_data[left].start_time + dequeue_data[left].dur
        return dequeue_data[left].corr_id if end_time > ts_time else None

    def _get_dispatch_func(self):
        func_list = []
        if self._enable_memory_compare or self._enable_operator_compare:
            func_list.append(self._picking_torch_op_event)
        if self._enable_operator_compare:
            func_list.append(self._picking_kernel_event)
            func_list.append(self._picking_flow_event)
        if self._enable_memory_compare:
            func_list.append(self._picking_task_queue_data)
        if self._enable_communication_compare:
            func_list.append(self._picking_communication_event)
        return func_list

    def _update_memory_list(self):
        if not os.path.exists(self._operator_memory_path):
            return
        memory_data = FileReader.read_csv_file(self._operator_memory_path)
        self._dequeue_data.sort(key=lambda x: x.start_time)
        for data in memory_data:
            if not data.get(Constant.ALLOCATION_TIME, 0):
                continue
            if "cann::" in data.get("Name", ""):
                ts_time = float(data.get(Constant.ALLOCATION_TIME, 0))
                matched_corr_id = self.__match_cann_memory_data(self._dequeue_data, ts_time)
                if matched_corr_id is not None:
                    self._memory_list.append({Constant.SIZE: float(data.get(Constant.SIZE, 0)),
                                              Constant.TS: self._enqueue_dict.get(matched_corr_id, 0),
                                              Constant.NAME: data.get(Constant.NAME, ""),
                                              Constant.ALLOCATION_TIME: float(data.get(Constant.ALLOCATION_TIME, 0)),
                                              Constant.RELEASE_TIME: data.get(Constant.RELEASE_TIME, 0)})
            self._memory_list.append({Constant.SIZE: float(data.get(Constant.SIZE, 0)),
                                      Constant.TS: float(data.get(Constant.ALLOCATION_TIME, 0)),
                                      Constant.ALLOCATION_TIME: float(data.get(Constant.ALLOCATION_TIME, 0)),
                                      Constant.RELEASE_TIME: data.get(Constant.RELEASE_TIME, 0)})

    def _update_communication_dict(self):
        for task_event in self._comm_task_list:
            for communication_op in self._comm_list:
                if task_event.start_time < communication_op.start_time or \
                        task_event.start_time > communication_op.end_time:
                    continue
                name_list = communication_op.lower_name.split("_")
                if len(name_list) >= 2:
                    self._communication_dict.setdefault(name_list[1], {}).setdefault("comm_task", {}).setdefault(
                        task_event.name, []).append(task_event.dur)
                break

    def _calculate_performance_time(self):
        self.__parse_info_json()
        self.__parse_mem_csv()
        self.__parse_kernel_csv()
        self.__parse_npu_trace_events()

    def _update_overall_metrics(self):
        # AI_CORE和EVENT_WAIT_SQE共存为计算流
        compute_stream = []
        parallel_stream = []
        if not self._npu_info_wrapper.is_cluster:
            # 单机单卡没有overlap analysis
            if len(self._npu_info_wrapper.ai_core_dict) == 1:
                compute_stream.append(min(self._npu_info_wrapper.ai_core_dict.keys()))
            elif len(self._npu_info_wrapper.ai_core_dict) == 2:  # 2个ai_core，存在并行流（当前最多2条算子计算流）
                compute_stream = list(
                    self._npu_info_wrapper.event_wait_sqe.keys() & self._npu_info_wrapper.ai_core_dict.keys())
                parallel_stream = list(self._npu_info_wrapper.ai_core_dict.keys() - set(compute_stream))
            else:
                print('[WARNING] Npu trace json file lack of Stream info')
                return
            cs_event_wait_sqe_list = self._npu_info_wrapper.event_wait_sqe[compute_stream[0]]
            if parallel_stream:
                cs_ai_core_list = self._npu_info_wrapper.ai_core_dict[parallel_stream[0]]
                sorted(cs_event_wait_sqe_list, key=lambda x: (x[0]))
                sorted(cs_ai_core_list, key=lambda x: (x[0]))
                self.parallel_time = self.__interval_intersection(cs_event_wait_sqe_list, cs_ai_core_list)
        self._overall_metrics.compute_time = self._npu_info_wrapper.compute_time / 10 ** 6 if \
            self._npu_info_wrapper.is_cluster else self._npu_info_wrapper.ai_core_res[compute_stream[0]] / 10 ** 6
        self._overall_metrics.other_time = max(0, self._overall_metrics.compute_time -
                                               self._overall_metrics.cube_time -
                                               self._overall_metrics.flash_attention_time_fwd -
                                               self._overall_metrics.flash_attention_time_bwd -
                                               self._overall_metrics.vec_time)
        self._overall_metrics.e2e_time = self._npu_info_wrapper.e2e_time / 10 ** 6 if \
            self._npu_info_wrapper.is_cluster else (self.max_stream_ts - self.min_stream_ts) / 10 ** 6
        self._overall_metrics.communication_not_overlapped = self._npu_info_wrapper.communication_time / 10 ** 6 \
            if self._npu_info_wrapper.is_cluster else (self._npu_info_wrapper.event_wait_sqe_res[compute_stream[0]]
                                                       - self.parallel_time) / 10 ** 6
        time_required = self._overall_metrics.compute_time + self._overall_metrics.communication_not_overlapped
        self._overall_metrics.sdma_time += self._npu_info_wrapper.sdma_time / 10 ** 6
        self._overall_metrics.sdma_num += self._npu_info_wrapper.sdma_num
        if self.npu_step_time:
            self._overall_metrics.scheduling_time = self.npu_step_time - time_required
        else:
            self._overall_metrics.scheduling_time = self._overall_metrics.e2e_time - time_required

    def _picking_communication_event(self, event: TraceEventBean):
        if event.pid != self._hccl_pid:
            return False
        if event.tid in self._hccl_op_tid_list:
            name_list = event.lower_name.split("_")
            if len(name_list) > 2:
                self._comm_list.append(event)
                self._communication_dict.setdefault(name_list[1], {}).setdefault("comm_list", []).append(event.dur)
        else:
            self._comm_task_list.append(event)
        return True

    def _picking_torch_op_event(self, event: TraceEventBean):
        if event.lower_cat == "cpu_op":
            self._torch_op_data.append(event.event)
            return True
        return False

    def _picking_kernel_event(self, event: TraceEventBean):
        if event.pid == self._kernel_pid and event.is_x_mode():
            self._all_kernels[f"{event.pid}-{event.tid}-{event.start_time}"] = event
            return True
        return False

    def _picking_flow_event(self, event: TraceEventBean):
        if event.lower_cat == "async_npu":
            if event.is_flow_start():
                self._flow_dict.setdefault(event.id, {})["start"] = event
            elif event.is_flow_end():
                self._flow_dict.setdefault(event.id, {})["end"] = event
            return True
        return False

    def _picking_task_queue_data(self, event: TraceEventBean):
        if event.lower_cat == "enqueue":
            self._enqueue_dict[event.corr_id] = event.start_time
        elif event.lower_cat == "dequeue":
            self._dequeue_data.append(event)

    def __filter_meta_id(self):
        if not self._enable_communication_compare and not self._enable_operator_compare:
            return
        for event in self._trace_events:
            if event.is_process_meta():
                if event.is_hccl_process_name():
                    self._hccl_pid = event.pid
                elif event.is_npu_process_name():
                    self._kernel_pid = event.pid
        if not self._enable_communication_compare:
            return
        for event in self._trace_events:
            if event.is_thread_meta():
                if event.pid != self._hccl_pid:
                    continue
                if event.is_communication_op_thread():
                    self._hccl_op_tid_list.append(event.tid)

    def __parse_info_json(self):
        if not os.path.exists(self._info_json_path):
            return
        json_data = FileReader.read_trace_file(self._info_json_path)
        if not json_data:
            return
        if "ProfilerActivity.CPU" in json_data.get('config', {}).get('common_config', {}).get('activities', []):
            return
        if 'Level0' != json_data.get('config', {}).get('experimental_config', {}).get('_profiler_level', ''):
            return
        self._overall_metrics.minimal_profiling = True

    def __parse_kernel_csv(self):
        if not os.path.exists(self._kernel_detail_path):
            print('[WARNING] Npu kernel details csv file is not available.')
            return
        PathManager.check_path_readable(self._kernel_detail_path)
        FileManager.check_file_size(self._kernel_detail_path)
        info = pd.read_csv(self._kernel_detail_path, index_col=None)
        if info.get('mac_time(us)') is None and info.get('aiv_vec_time(us)') is None:
            self._overall_metrics.hide_op_details = True
            return
        for i in range(len(info['Model ID'])):
            op_type = info.loc[i, 'Type']
            name = info.loc[i, 'Name']
            aiv_vec_time = info.loc[i, 'aiv_vec_time(us)'] if info.get('aiv_vec_time(us)') is not None else None
            mac_time = info.loc[i, 'mac_time(us)'] if info.get('mac_time(us)') is not None else None
            if pd.isna(aiv_vec_time) and pd.isna(mac_time):
                continue
            task_durations = info.loc[i, 'Duration(us)']
            if self.FLASH_ATTENTION in op_type.lower():
                if 'bwd' in op_type.lower() or 'grad' in op_type.lower():
                    self._overall_metrics.flash_attention_time_bwd += task_durations
                    self._overall_metrics.fa_num_bwd += 1
                else:
                    self._overall_metrics.flash_attention_time_fwd += task_durations
                    self._overall_metrics.fa_num_fwd += 1
            elif name.lower().startswith(self.ACLNNINPLACE_COPY) and self.TENSORMOVE in name.lower():
                self._overall_metrics.sdma_time += task_durations
                self._overall_metrics.sdma_num += 1
            else:
                is_vec = (aiv_vec_time and aiv_vec_time > 0) or (mac_time is not None and mac_time == 0)
                if is_vec:
                    self._overall_metrics.vec_time += task_durations
                    self._overall_metrics.vec_num += 1
                else:
                    self._overall_metrics.cube_time += task_durations
                    self._overall_metrics.cube_num += 1

        self._overall_metrics.cube_time = self._overall_metrics.cube_time / 10 ** 6
        self._overall_metrics.vec_time = self._overall_metrics.vec_time / 10 ** 6
        self._overall_metrics.flash_attention_time_bwd = self._overall_metrics.flash_attention_time_bwd / 10 ** 6
        self._overall_metrics.flash_attention_time_fwd = self._overall_metrics.flash_attention_time_fwd / 10 ** 6
        self._overall_metrics.sdma_time = self._overall_metrics.sdma_time / 10 ** 6

    def __parse_mem_csv(self):
        if not os.path.exists(self._memory_record_path):
            print('[INFO] Npu op memory csv file is not available.')
            return
        try:
            PathManager.check_path_readable(self._memory_record_path)
            FileManager.check_file_size(self._memory_record_path)
            info = pd.read_csv(self._memory_record_path, usecols=['Total Reserved(MB)'], index_col=None)
        except ValueError:
            print('[ERROR] Load memory info failed.')
        else:
            self._overall_metrics.memory_used = max(info.get('Total Reserved(MB)')) / 1024

    def __parse_npu_trace_events(self):
        min_ts = sys.float_info.max
        max_ts = sys.float_info.min
        for event in self._trace_events:
            self.__get_ts_by_task_type(event, self._npu_info_wrapper.event_wait_sqe,
                                       self._npu_info_wrapper.ai_core_dict,
                                       self._npu_info_wrapper.event_wait_sqe_res, self._npu_info_wrapper.ai_core_res)
            if event.is_computing_event():
                self._npu_info_wrapper.is_cluster = True
                self._npu_info_wrapper.compute_time += event.dur
                min_ts = event.start_time if event.start_time < min_ts else min_ts
                max_ts = event.end_time if event.end_time > max_ts else max_ts
            elif event.is_comm_not_overlap():
                self._npu_info_wrapper.is_cluster = True
                self._npu_info_wrapper.communication_time += event.dur
                min_ts = event.start_time if event.start_time < min_ts else min_ts
                max_ts = event.end_time if event.end_time > max_ts else max_ts
        self._npu_info_wrapper.sdma_time, self._npu_info_wrapper.sdma_num = \
            self.__get_sdma_para(self._sdma_sqe,
                                 self._sdma_num_cnt,
                                 self._npu_info_wrapper.ai_core_dict,
                                 self._npu_info_wrapper.event_wait_sqe)

        self._npu_info_wrapper.e2e_time = max_ts - min_ts

    def __get_ts_by_task_type(self, event: TraceEventBean, event_wait_sqe, ai_core_dict, enent_wait_res, ai_core_res):
        if event.stream_id:
            stream_id = event.stream_id
            if event.task_type == 'EVENT_WAIT_SQE':
                enent_wait_res[stream_id] += event.dur
                event_wait_sqe[stream_id].append([event.start_time, event.end_time])
            elif event.task_type in ('SDMA_SQE', 'PCIE_DMA_SQE'):
                self._sdma_sqe[stream_id] += event.dur
                self._sdma_num_cnt[stream_id] += 1
            elif event.task_type in ('AI_CORE', 'MIX_AIC', 'MIX_AIV', 'AI_CPU', 'AI_VECTOR_CORE', 'FFTS_PLUS'):
                ai_core_res[stream_id] += event.dur
                ai_core_dict[stream_id].append([event.start_time, event.end_time])
            self.min_stream_ts = event.start_time if event.start_time < self.min_stream_ts else self.min_stream_ts
            self.max_stream_ts = event.end_time if event.end_time > self.max_stream_ts else self.max_stream_ts

    def __get_sdma_para(self, sdma_sqe, sdma_num_cnt, ai_core_dict, event_wait_sqe) -> (float, int):
        compute_stream = []
        parallel_stream = []
        sdma_time = 0.0
        sdma_parallel_time = 0.0
        sdma_num = 0
        sdma_parallel_num = 0
        if len(ai_core_dict) == 1:
            compute_stream.append(min(ai_core_dict.keys()))
        elif len(ai_core_dict) == 2:  # 2个ai_core，存在并行流（当前最多2条算子计算流）
            compute_stream = list(event_wait_sqe.keys() & ai_core_dict.keys())
            parallel_stream = list(ai_core_dict.keys() - set(compute_stream))
        else:
            print('[WARNING] Npu Compute Stream Num Error.')
        if parallel_stream:
            sdma_parallel_time = sdma_sqe[parallel_stream[0]]
            sdma_parallel_num = sdma_num_cnt[parallel_stream[0]]
        if compute_stream:
            sdma_time = sdma_sqe[compute_stream[0]] + sdma_parallel_time
            sdma_num = sdma_num_cnt[compute_stream[0]] + sdma_parallel_num
        return sdma_time, sdma_num
