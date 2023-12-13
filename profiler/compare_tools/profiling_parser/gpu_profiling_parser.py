from collections import defaultdict, Counter

from compare_bean.origin_data_bean.trace_event_bean import TraceEventBean
from profiling_parser.base_profiling_parser import BaseProfilingParser
from utils.args_manager import ArgsManager
from utils.constant import Constant


class OpTimeWarper:
    def __init__(
            self,
            cube_time: float = 0.0,
            sdma_time: float = 0.0,
            vec_time: float = 0.0,
            fa_time_fwd: float = 0.0,
            fa_time_bwd: float = 0.0,
            all_op_time: float = 0.0,
            compute_stream_dur: float = 0.0,
            cube_num: int = 0,
            vec_num: int = 0,
            sdma_num: int = 0,
            fa_num_bwd: int = 0,
            fa_num_fwd: int = 0
    ):
        self.cube_time = cube_time
        self.sdma_time = sdma_time
        self.vec_time = vec_time
        self.fa_time_fwd = fa_time_fwd
        self.fa_time_bwd = fa_time_bwd
        self.all_op_time = all_op_time
        self.compute_stream_dur = compute_stream_dur
        self.cube_num = cube_num
        self.vec_num = vec_num
        self.sdma_num = sdma_num
        self.fa_num_bwd = fa_num_bwd
        self.fa_num_fwd = fa_num_fwd


class GPUProfilingParser(BaseProfilingParser):
    NCCL_MARK = 'nccl'
    CUBE_MARK = 'gemm'
    FA_MARK_LIST = [['fmha', 'kernel'], ['flash', 'kernel']]
    SDMA_MARK_LIST = ['htod', 'dtod', 'dtoh', 'memset (device)']

    def __init__(self, args: any, path_dict: dict):
        super().__init__(args, path_dict)
        self._trace_events = [TraceEventBean(event) for event in self._trace_events.get("traceEvents", [])]
        self._flow_cat = (ArgsManager().args.gpu_flow_cat,) if ArgsManager().args.gpu_flow_cat else (
            "async_gpu", "async_cpu_to_gpu", "ac2g", "async")
        self._compute_stream_id = self._infer_compute_stream_id()
        self._time_wrapper = OpTimeWarper()
        self._marks = defaultdict(int)

    @classmethod
    def __is_flash_attention(cls, name: str):
        for fa_mark in cls.FA_MARK_LIST:
            if not len([1 for mark in fa_mark if mark not in name.lower()]):
                return True
        return False

    @classmethod
    def __is_sdma_time(cls, name: str):
        for mark in cls.SDMA_MARK_LIST:
            if mark in name.lower():
                return True
        return False

    def _update_memory_list(self):
        if not self._enable_memory_compare:
            return
        self._memory_events.sort(key=lambda x: x.start_time)
        addr_dict = {}
        for memory_event in self._memory_events:
            allocate_bytes = memory_event.args.get("Bytes", 0) / Constant.BYTE_TO_KB
            record = addr_dict.get(memory_event.args.get("Addr"))
            if allocate_bytes > 0:
                if record:
                    self._memory_list.append(record)
                addr_dict[memory_event.args.get("Addr")] = {Constant.SIZE: allocate_bytes,
                                                            Constant.TS: memory_event.start_time,
                                                            Constant.ALLOCATION_TIME: memory_event.start_time}
            if allocate_bytes < 0 and record:
                if abs(allocate_bytes) == record.get(Constant.SIZE):
                    record[Constant.RELEASE_TIME] = memory_event.start_time
                    self._memory_list.append(record)
                del addr_dict[memory_event.args.get("Addr")]

    def _calculate_performance_time(self):
        for event in self._trace_events:
            if event.args and event.args.get('stream') == self._compute_stream_id:
                self._time_wrapper.compute_stream_dur += event.dur
            if not event.is_valid_event():
                continue
            if event.args and event.args.get('stream') == self._compute_stream_id:
                if self.__is_sdma_time(event.name):
                    self._time_wrapper.sdma_time += float(event.dur)
                    self._time_wrapper.sdma_num += 1
                    continue
            if event.lower_cat != 'kernel':
                continue
            if self.NCCL_MARK in event.lower_name:
                for timestep in range(int(event.start_time + 1), int(event.end_time + 1)):
                    self._marks[str(timestep)] += 1  # mark this timestep in communication stream
                continue
            else:
                for timestep in range(int(event.start_time + 1), int(event.end_time + 1)):
                    self._marks[str(timestep)] += -100  # mark this timestep in compute stream
            if self.__is_flash_attention(event.name):
                if 'bwd' in event.lower_name:
                    self._time_wrapper.fa_time_bwd += event.dur
                    self._time_wrapper.fa_num_bwd += 1
                else:
                    self._time_wrapper.fa_time_fwd += event.dur
                    self._time_wrapper.fa_num_fwd += 1
            elif self.CUBE_MARK in event.lower_name:
                self._time_wrapper.cube_num += 1
                self._time_wrapper.cube_time += event.dur
            else:
                self._time_wrapper.vec_num += 1
                self._time_wrapper.vec_time += event.dur
            self._time_wrapper.all_op_time += event.dur

    def _update_overall_metrics(self):
        self._overall_metrics.compute_time = len([_ for _, value in self._marks.items() if value < 0]) / 10 ** 6
        self._overall_metrics.communication_not_overlapped = len(
            [_ for _, value in self._marks.items() if value > 0]) / 10 ** 6
        self._overall_metrics.flash_attention_time_bwd = self._time_wrapper.fa_time_bwd / 10 ** 6
        self._overall_metrics.flash_attention_time_fwd = self._time_wrapper.fa_time_fwd / 10 ** 6
        self._overall_metrics.cube_time = self._time_wrapper.cube_time / 10 ** 6
        self._overall_metrics.vec_time = self._overall_metrics.compute_time - (
                self._time_wrapper.cube_time + self._time_wrapper.fa_time_fwd + self._time_wrapper.fa_time_bwd) / 10 ** 6
        self._overall_metrics.cube_num = self._time_wrapper.cube_num
        self._overall_metrics.vec_num = self._time_wrapper.vec_num
        self._overall_metrics.sdma_num = self._time_wrapper.sdma_num
        self._overall_metrics.fa_num_bwd = self._time_wrapper.fa_num_bwd
        self._overall_metrics.fa_num_fwd = self._time_wrapper.fa_num_fwd
        self._overall_metrics.sdma_time = self._time_wrapper.sdma_time / 10 ** 6
        self.__parse_e2e_time()
        self._overall_metrics.scheduling_time = self._overall_metrics.e2e_time - self._overall_metrics.compute_time - \
                                                self._overall_metrics.communication_not_overlapped
        self.__parse_memory_reserved()

    def _picking_communication_event(self, event: TraceEventBean):
        if event.lower_cat == "kernel" and event.lower_name.split("_")[0] == "ncclkernel":
            name_list = event.lower_name.split("_")
            if len(name_list) > 2:
                self._communication_dict.setdefault(name_list[1], {}).setdefault("comm_list", []).append(event.dur)
            return True
        return False

    def _picking_memory_event(self, event: TraceEventBean):
        if event.lower_name == '[memory]' and event.device_id >= 0:
            self._memory_events.append(event)
            return True
        return False

    def _picking_torch_op_event(self, event: TraceEventBean):
        if event.lower_cat in ("cpu_op", "user_annotation", "cuda_runtime", "operator"):
            self._torch_op_data.append(event.event)
            return True
        return False

    def _picking_kernel_event(self, event: TraceEventBean):
        if event.lower_cat == "kernel" and event.lower_name.split("_")[0] != "ncclkernel":
            self._all_kernels[f"{event.pid}-{event.tid}-{event.start_time}"] = event
            return True
        return False

    def _picking_flow_event(self, event: TraceEventBean):
        if event.lower_cat in self._flow_cat:
            if event.is_flow_start():
                self._flow_dict.setdefault(event.id, {})["start"] = event
            elif event.is_flow_end():
                self._flow_dict.setdefault(event.id, {})["end"] = event
            return True
        return False

    def __parse_e2e_time(self):
        compute_events_timeline = [event for event in self._trace_events if event.args and event.args.get('stream')]
        compute_events_timeline = sorted(compute_events_timeline, key=lambda event: event.start_time)
        self._overall_metrics.e2e_time = (compute_events_timeline[-1].end_time - compute_events_timeline[
            0].start_time) / 10 ** 6

    def __parse_memory_reserved(self):
        memories = [event.total_reserved for event in self._memory_events]
        if not memories:
            print("[INFO] Gpu profiling data doesn't contain memory info.")
            return
        self._overall_metrics.memory_used = max(memories) / 1024 ** 3

    def _get_dispatch_func(self):
        func_list = []
        if self._enable_memory_compare or self._enable_operator_compare:
            func_list.append(self._picking_torch_op_event)
        if self._enable_operator_compare:
            func_list.append(self._picking_kernel_event)
            func_list.append(self._picking_flow_event)
        if self._enable_memory_compare or self._enable_profiling_compare:
            func_list.append(self._picking_memory_event)
        if self._enable_communication_compare:
            func_list.append(self._picking_communication_event)
        return func_list

    def _infer_compute_stream_id(self):
        if not self._enable_profiling_compare:
            return -1
        kernel_stream_ids = []
        for event in self._trace_events:
            is_kernel_exec_event = event.lower_cat == 'kernel' and self.NCCL_MARK not in event.lower_name
            if is_kernel_exec_event and event.stream:
                kernel_stream_ids.append(event.stream)
        if not kernel_stream_ids:
            raise RuntimeError('[ERROR] The profiling data does not contain kernel running data.')
        counter = Counter(kernel_stream_ids)
        return counter.most_common(1)[0][0]
