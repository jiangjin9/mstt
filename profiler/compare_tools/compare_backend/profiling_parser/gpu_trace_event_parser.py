from profiler.prof_common.constant import Constant


class GPUTraceEventParser:
    FLOW_CAT = ("async_gpu", "async_cpu_to_gpu", "ac2g", "async")
    TORCH_OP_CAT = ("cpu_op", "user_annotation", "cuda_runtime", "operator", "runtime")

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