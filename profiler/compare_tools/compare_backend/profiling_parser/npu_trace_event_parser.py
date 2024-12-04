import ijson

from profiler.compare_tools.compare_backend.compare_bean.origin_data_bean.trace_event_bean import TraceEventBean
from profiler.prof_common.constant import Constant
from profiler.prof_common.file_manager import FileManager
from profiler.prof_common.path_manager import PathManager


class NPUTraceEventParser:
    TORCH_OP_CAT = "cpu_op"
    FLOW_CAT = "async_npu"

    def __init__(self, json_path, data_list, **kwargs):
        self._json_path = json_path
        self._dispatch_func_map = {
            Constant.TORCH_OP: self._picking_torch_op_event,
            Constant.KERNEL_EVENT: self._picking_kernel_event,
            Constant.TORCH_TO_NPU_FLOW: self._picking_torch_to_npu_flow_event,
            Constant.PYTHON_FUNCTION: self._picking_python_function_event
            Constant.FWD_BWD_FLOW: self._picking_fwdbwd_flow_event,
            Constant.HCCL_EVENT: self._picking_hccl_op_event,
            Constant.HCCL_TASK_EVENT: self._picking_hccl_task_event,
            Constant.ENQUEUE: self._picking_enqueue_data,
            Constant.DEQUEUE: self._picking_dequeue_data,
            Constant.OVERLAP_ANALYSIS: self._picking_overlap_analysis_data
        }
        self._dispatch_func = [func for data, func in self._dispatch_func_map.items() if data in data_list]
        self._hccl_pid = kwargs.get("hccl_pid")
        self._kernel_pid = kwargs.get("kernel_pid")
        self._hccl_op_tid_list = kwargs.get("hccl_op_tid_list")
        self._overlap_pid = kwargs.get("overlap_pid")
        self._result_data = {}
        self._cur_func_index = 0

    def parse_data(self):
        if not self._dispatch_func:
            return self._result_data
        PathManager.check_path_readable(self._json_path)
        FileManager.check_file_size(self._json_path)
        with open(self._json_path, 'r') as file:
            data = ijson.items(file, 'item')
            index_list = list(range(0, len(self._dispatch_func))) * 2
            for event in data:
                event = TraceEventBean(event)
                if not event.is_dict():
                    continue
                if event.is_m_mode():
                    continue
                self.__picking_event(event, index_list)

    def __picking_event(self, event: TraceEventBean, index_list: list):
        for index in range(self._cur_func_index, self._cur_func_index + len(self._dispatch_func)):
            func_index = index_list[index]
            res = self._dispatch_func[func_index](event)
            if res:
                self._cur_func_index = func_index
                break

    def _picking_torch_op_event(self, event: TraceEventBean):
        if event.lower_cat == self.TORCH_OP_CAT:
            self._result_data.setdefault(Constant.TORCH_OP, []).append(event)
            return True
        return False

    def _picking_kernel_event(self, event: TraceEventBean):
        if event.pid == self._kernel_pid and event.is_x_mode():
            self._result_data.setdefault(Constant.KERNEL_EVENT, {})[
                f"{event.pid}-{event.tid}-{event.start_time}"] = event
            return True
        return False

    def _picking_torch_to_npu_flow_event(self, event: TraceEventBean):
        if event.lower_cat == self.FLOW_CAT:
            if event.is_flow_start():
                self._result_data.setdefault(Constant.TORCH_TO_NPU_FLOW, {}).setdefault(event.id, {})["start"] = event
            elif event.is_flow_end():
                self._result_data.setdefault(Constant.TORCH_TO_NPU_FLOW, {}).setdefault(event.id, {})["end"] = event
            return True
        return False

    def _picking_python_function_event(self, event: TraceEventBean):
        if event.is_python_function():
            self._result_data.setdefault(Constant.PYTHON_FUNCTION).append(event)
            return True
        return False

    def _picking_fwdbwd_flow_event(self, event: TraceEventBean):
        if event.is_fwdbwd():
            if event.is_flow_start():
                self._result_data.setdefault(Constant.FWD_BWD_FLOW).setdefault(event.id, {})["start"] = event
            elif event.is_flow_end():
                self._result_data.setdefault(Constant.FWD_BWD_FLOW).setdefault(event.id, {})["end"] = event
            return True
        return False

    def _picking_hccl_op_event(self, event: TraceEventBean):
        if event.pid == self._hccl_pid and event.is_x_mode() and event.tid in self._hccl_op_tid_list:
            self._result_data.setdefault(Constant.HCCL_EVENT, []).append(event)
            return True
        return False

    def _picking_hccl_task_event(self, event: TraceEventBean):
        if event.pid == self._hccl_pid and event.is_x_mode() and event.tid not in self._hccl_op_tid_list:
            self._result_data.setdefault(Constant.HCCL_TASK_EVENT, []).append(event)
            return True
        return False

    def _picking_enqueue_data(self, event: TraceEventBean):
        if event.is_enqueue():
            self._result_data.setdefault(Constant.ENQUEUE, {})[event.corr_id] = event.start_time
            return True
        return False

    def _picking_dequeue_data(self, event: TraceEventBean):
        if event.is_dequeue():
            self._result_data.setdefault(Constant.DEQUEUE, []).append(event)
            return True
        return False

    def _picking_overlap_analysis_data(self, event: TraceEventBean):
        if event.pid == self._overlap_pid:
            self._result_data.setdefault(Constant.OVERLAP_ANALYSIS).append(event)
            return True
        return False
