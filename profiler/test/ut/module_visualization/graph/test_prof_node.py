import copy
from unittest import TestCase

from profiler.module_visualization.graph.prof_node import ProfNode
from profiler.prof_common.constant import Constant
from profiler.prof_common.trace_event_bean import TraceEventBean


class Kernel:
    def __init__(self, dur):
        self._dur = dur

    @property
    def dur(self):
        return self._dur

    @property
    def kernel_info(self):
        return ["op1", 2]

    @property
    def name(self):
        return "comm_1"


class TestProfNode(TestCase):
    trace_event = TraceEventBean(
        {"ts": 1, "dur": 5, "name": "nn.Module: BACKWARD_1", "args": {"Input Dims": 1, "Input type": 2}})
    event = {"ts": 1, "dur": 5, "name": "nn.Module: BACKWARD_1", "args": {"Input Dims": 1, "Input type": 2}}

    def test_node_id_should_return_one_when_set_id_as_one(self):
        self.trace_event.set_id(1)
        prof_node = ProfNode(self.trace_event)
        self.assertEqual(1, prof_node.node_id)

    def test_node_type_should_return_nine_when_not_set_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.VIRTUAL_TYPE
        self.assertEqual(Constant.VIRTUAL_TYPE, prof_node.node_type)

    def test_node_type_should_return_zero_when_set_module_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        self.assertEqual(Constant.MODULE_TYPE, prof_node.node_type)

    def test_step_id_should_return_five_when_set_step_id_as_five(self):
        prof_node = ProfNode(self.trace_event)
        prof_node.step_id = 5
        self.assertEqual(5, prof_node.step_id)

    def test_micro_step_id_return_five_when_set_micro_step_id_as_five(self):
        prof_node = ProfNode(self.trace_event)
        prof_node.micro_step_id = 5
        self.assertEqual(5, prof_node.micro_step_id)

    def test_is_backward_should_return_true_when_given_fwd_module(self):
        self.trace_event.set_id("nn.Module: BACKWARD_1")
        prof_node = ProfNode(self.trace_event)
        self.assertTrue(prof_node.is_backward)

    def test_is_backward_should_return_false_when_given_fwd_module(self):
        self.trace_event.set_id("nn.Module: GPT")
        prof_node = ProfNode(self.trace_event)
        self.assertFalse(prof_node.is_backward)

    def test_fwd_bwd_id_should_return_one_when_given_one(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.fwd_bwd_id = 1
        self.assertEqual(1, prof_node.fwd_bwd_id)

    def test_is_bwd_should_return_true_when_given_fwd_module(self):
        self.trace_event.set_id("nn.Module: Linear(BACKWARD)_1")
        prof_node = ProfNode(self.trace_event)
        self.assertTrue(prof_node.is_bwd)

    def test_total_kernels_should_return_all_sub_nodes_kernels_when_virtual_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.VIRTUAL_TYPE
        sub_node = ProfNode(TraceEventBean(self.event))
        sub_node._event.event_type = Constant.MODULE_TYPE
        sub_node.update_kernel_total_list([1, 2])
        prof_node.update_child_nodes(sub_node)
        prof_node.update_child_nodes(sub_node)
        self.assertEqual(4, len(prof_node.total_kernels))

    def test_total_kernels_should_return_kernels_when_module_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        prof_node.update_kernel_total_list([1, 2])
        self.assertEqual(2, len(prof_node.total_kernels))

    def test_total_communications_should_return_all_sub_nodes_communications_when_virtual_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.VIRTUAL_TYPE
        sub_node = ProfNode(TraceEventBean(self.event))
        sub_node._event.event_type = Constant.MODULE_TYPE
        sub_node.update_communication_total_list([1, 2])
        prof_node.update_child_nodes(sub_node)
        prof_node.update_child_nodes(sub_node)
        self.assertEqual(4, len(prof_node.total_communications))

    def test_total_communications_should_return_communications_when_module_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        prof_node.update_communication_total_list([1, 2])
        self.assertEqual(2, len(prof_node.total_communications))

    def test_host_total_dur_should_return_all_sub_nodes_dur_when_virtual_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.VIRTUAL_TYPE
        sub_node = ProfNode(TraceEventBean(self.event))
        sub_node._event.event_type = Constant.MODULE_TYPE
        prof_node.update_child_nodes(sub_node)
        prof_node.update_child_nodes(sub_node)
        self.assertEqual(10, prof_node.host_total_dur)

    def test_host_total_dur_should_return_total_dur_when_module_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        self.assertEqual(5, prof_node.host_total_dur)

    def test_host_self_dur_should_return_zero_when_virtual_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.VIRTUAL_TYPE
        self.assertEqual(0, prof_node.host_self_dur)

    def test_host_self_dur_should_return_self_dur_when_module_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        self.assertEqual(5, prof_node.host_self_dur)

    def test_device_total_dur_should_return_all_sub_nodes_dur_when_virtual_node_type(self):
        kernel_1 = Kernel(5)
        kernel_2 = Kernel(7)
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.VIRTUAL_TYPE

        sub_node = ProfNode(TraceEventBean(self.event))
        sub_node._event.event_type = Constant.OPERATOR_TYPE
        sub_node.update_kernel_total_list([kernel_1, kernel_2])

        prof_node.update_child_nodes(sub_node)
        prof_node.update_child_nodes(sub_node)
        self.assertEqual(24, prof_node.device_total_dur)

    def test_device_total_dur_should_return_total_dur_when_module_node_type(self):
        kernel_1 = Kernel(5)
        kernel_2 = Kernel(7)
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        prof_node.update_kernel_total_list([kernel_1, kernel_2])
        self.assertEqual(12, prof_node.device_total_dur)

    def test_device_self_dur_should_return_zero_when_virtual_node_type(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.VIRTUAL_TYPE
        sub_node = ProfNode(self.trace_event)
        prof_node.update_child_nodes(sub_node)
        prof_node.update_child_nodes(sub_node)
        self.assertEqual(0, prof_node.device_self_dur)

    def test_device_self_dur_should_return_self_dur_when_module_node_type(self):
        kernel_1 = Kernel(5)
        kernel_2 = Kernel(7)
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        prof_node.update_kernel_total_list([kernel_1, kernel_2])
        sub_node = ProfNode(self.trace_event)
        sub_node.update_kernel_total_list([kernel_1])
        prof_node.update_child_nodes(sub_node)
        prof_node.update_child_nodes(sub_node)
        self.assertEqual(2, prof_node.device_self_dur)

    def test_input_data_should_return_dict_when_given_input_shapes(self) -> dict:
        prof_node = ProfNode(self.trace_event)
        self.assertEqual(prof_node.input_data, {"Input Dims": 1, "Input type": 2})

    def test_kernel_data_should_return_list_when_given_kernel_list(self) -> list:
        kernel = Kernel(5)
        prof_node = ProfNode(self.trace_event)
        prof_node.update_kernel_total_list([kernel, kernel])
        self.assertEqual([["op1", 2], ["op1", 2]], prof_node.kernel_data)

    def test_communication_data_should_return_list_when_given_communication_list(self) -> list:
        comm = Kernel(6)
        prof_node = ProfNode(self.trace_event)
        prof_node._event.event_type = Constant.MODULE_TYPE
        prof_node.update_communication_total_list([comm, comm])
        self.assertEqual([["comm_1", 6], ["comm_1", 6]], prof_node.communication_data)

    def test_overall_data_should_return_dict_when_given_data(self):
        prof_node = ProfNode(self.trace_event)
        prof_node._computing_time = 5
        prof_node._uncovered_comm_time = 7
        prof_node._free_time = 3
        self.assertEqual({"Computing Time(us)": 5,
                          "Uncovered Communication Time(us)": 7,
                          "Free Time(us)": 3}, prof_node.overall_data)

    def test_update_child_precision_index_should_return_data_when_given_data(self):
        prof_node = ProfNode(self.trace_event)
        prof_node.precision_index = 5
        self.assertEqual(5, prof_node.precision_index)

    def test_update_bwd_overall_metrics_should_return_data_when_given_data(self):
        overall_metrics = {"computing": 5, "communication": 6}
        prof_node = ProfNode(self.trace_event)
        prof_node.update_bwd_overall_metrics(overall_metrics)
        self.assertEqual(prof_node._bwd_overall_data, overall_metrics)
