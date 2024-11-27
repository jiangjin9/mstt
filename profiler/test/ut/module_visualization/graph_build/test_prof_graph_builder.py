from unittest import TestCase
from unittest.mock import patch

from decimal import Decimal

from profiler.prof_common.utils import convert_to_decimal
from profiler.module_visualization.graph.prof_node import ProfNode
from profiler.prof_common.constant import Constant
from profiler.module_visualization.graph_build.prof_graph_builder import ProfGraphBuilder
from profiler.prof_common.trace_event_bean import TraceEventBean


class TestProfGraphBuilder(TestCase):
    def test_create_event_bean_from_ops_should_return_when_valid_data(self):
        op_list = [TraceEventBean({"ts": 1, "dur": 0.1}),
                   TraceEventBean({"ts": 2, "dur": 0.3}),
                   TraceEventBean({"ts": 3, "dur": 0.5}),
                   TraceEventBean({"ts": 4, "dur": 0.4})]
        return_event = ProfGraphBuilder._create_event_bean_from_ops(op_list, "BWD")
        self.assertEqual(return_event.start_time, convert_to_decimal(1) - Decimal("0.0001"))
        self.assertEqual(return_event.dur, 3.4001)
        self.assertEqual(return_event.event_type, Constant.MODULE_TYPE)

    def test_trans_flow_to_dict_should_return_when_valid_data(self):
        flow_events = {
            1: {"start": TraceEventBean({"ts": 2})},
            2: {"start": TraceEventBean({"ts": 3}), "end": TraceEventBean({"ts": 4})},
            3: {"start": TraceEventBean({"ts": 3}), "end": TraceEventBean({"ts": 6})},
            4: {"end": TraceEventBean({"ts": 5})}
        }
        end_events = [TraceEventBean({"ts": 4}), TraceEventBean({"ts": 6}), TraceEventBean({"ts": 7})]
        return_values = ProfGraphBuilder._trans_flow_to_dict(flow_events, end_events)
        self.assertEqual(len(return_values), 1)
        for event in return_values.get(3, []):
            self.assertIn(event.start_time, (4, 6))

    def test_create_virtual_node_should_return_when_valid_data(self):
        pass

    def test_set_event_order_id_should_return_when_valid_data(self):
        all_events = [TraceEventBean({"name": "a"}), TraceEventBean({"name": "a"}), TraceEventBean({"name": "b"}),
                      TraceEventBean({"name": "c"}), TraceEventBean({"name": "c"}), TraceEventBean({"name": "c"})]
        return_value = ["a_0", "a_1", "b_0", "c_0", "c_1", "c_2"]
        ProfGraphBuilder._set_event_order_id(all_events)
        for index, event in enumerate(all_events):
            self.assertEqual(return_value[index], event.unique_id)

    def test_find_bwd_module_should_return_none_when_without_event(self):
        with patch("profiler.module_visualization.graph_build.prof_graph_builder.ProfGraphBuilder.__init__",
                   return_value=None):
            builder = ProfGraphBuilder()
            builder._prof_data = {}
            self.assertEqual(builder.find_bwd_module(), [])
            builder._prof_data = {Constant.FWD_BWD_FLOW: {}, Constant.MODULE_EVENT: [1, 2]}
            self.assertEqual(builder.find_bwd_module(), [])
            builder._prof_data = {Constant.MODULE_EVENT: [1, 2], Constant.CPU_OP_EVENT: [1, 2]}
            self.assertEqual(builder.find_bwd_module(), [])
            builder._prof_data = {Constant.CPU_OP_EVENT: [1, 2], Constant.FWD_BWD_FLOW: {1: {}}}
            self.assertEqual(builder.find_bwd_module(), [])

    def test_find_bwd_module_should_return_none_when_without_bwd_tid(self):
        with patch("profiler.module_visualization.graph_build.prof_graph_builder.ProfGraphBuilder.__init__",
                   return_value=None):
            builder = ProfGraphBuilder()
            builder._prof_data = {
                Constant.FWD_BWD_FLOW: {2: {"end": TraceEventBean({"ts": 4, "tid": 1})}},
                Constant.MODULE_EVENT: [TraceEventBean({"ts": 4, "tid": 1})],
                Constant.CPU_OP_EVENT: [1, 2]
            }
            self.assertEqual(builder.find_bwd_module(), [])

    def test_find_bwd_module_should_return_bwd_module_when_have_bwd_tid(self):
        with patch("profiler.module_visualization.graph_build.prof_graph_builder.ProfGraphBuilder.__init__",
                   return_value=None):
            builder = ProfGraphBuilder()
            builder._prof_data = {
                Constant.FWD_BWD_FLOW: {
                    2: {"end": TraceEventBean({"ts": 4, "tid": 1}), "start": TraceEventBean({"ts": 2, "tid": 2})}},
                Constant.MODULE_EVENT: [TraceEventBean({"ts": 4, "tid": 2})],
                Constant.CPU_OP_EVENT: [TraceEventBean({"ts": 1, "tid": 1}),
                                        TraceEventBean({"ts": 1, "tid": 1}),
                                        TraceEventBean({"ts": 1, "tid": 2}),
                                        TraceEventBean({"ts": 1, "tid": 2}),
                                        TraceEventBean({"ts": 1, "tid": 1}),
                                        TraceEventBean({"ts": 1, "tid": 2})]
            }
            return_value = builder.find_bwd_module()
            self.assertEqual(len(return_value), 2)

    def test_update_step_info_should_return_when_with_step(self):
        with patch("profiler.module_visualization.graph_build.prof_graph_builder.ProfGraphBuilder.__init__",
                   return_value=None):
            builder = ProfGraphBuilder()
            builder._prof_data = {Constant.STEP_EVENT: [TraceEventBean({"ts": 1, "dur": 5, "name": "ProfilerStep#7"}),
                                                        TraceEventBean({"ts": 7, "dur": 5, "name": "ProfilerStep#8"})]}
            events = [
                TraceEventBean({"ts": 1, "dur": 1, "name": "a"}),
                TraceEventBean({"ts": 3, "dur": 1, "name": Constant.BACKWARD_MODULE}),
                TraceEventBean({"ts": 4, "dur": 1, "name": "a1"}),
                TraceEventBean({"ts": 5, "dur": 1, "name": Constant.BACKWARD_MODULE}),
                TraceEventBean({"ts": 7, "dur": 1, "name": "b"}),
                TraceEventBean({"ts": 9, "dur": 1, "name": Constant.BACKWARD_MODULE}),
                TraceEventBean({"ts": 10, "dur": 1, "name": "c"}),
            ]
            for event in events:
                event.set_id(event.name)
            return_values = [{"step_id": 7, "micro_step_id": 0}, {"step_id": 7, "micro_step_id": 0},
                             {"step_id": 7, "micro_step_id": 1}, {"step_id": 7, "micro_step_id": 1},
                             {"step_id": 8, "micro_step_id": 0}, {"step_id": 8, "micro_step_id": 0},
                             {"step_id": 8, "micro_step_id": 0}]
            root_node = ProfNode(TraceEventBean({}))
            root_node.reset_child_nodes([ProfNode(event) for event in events])
            builder._update_step_info(root_node)
            for index, node in enumerate(root_node.child_nodes):
                self.assertEqual(int(node.step_id), return_values[index].get("step_id"))
                self.assertEqual(int(node.micro_step_id), return_values[index].get("micro_step_id"))

    def test_update_step_info_should_return_when_without_step(self):
        with patch("profiler.module_visualization.graph_build.prof_graph_builder.ProfGraphBuilder.__init__",
                   return_value=None):
            builder = ProfGraphBuilder()
            builder._prof_data = {}
            events = [
                TraceEventBean({"ts": 1, "dur": 1, "name": "a"}),
                TraceEventBean({"ts": 3, "dur": 1, "name": Constant.BACKWARD_MODULE}),
                TraceEventBean({"ts": 4, "dur": 1, "name": "a1"}),
                TraceEventBean({"ts": 5, "dur": 1, "name": Constant.BACKWARD_MODULE}),
                TraceEventBean({"ts": 7, "dur": 1, "name": "b"}),
                TraceEventBean({"ts": 9, "dur": 1, "name": Constant.BACKWARD_MODULE}),
                TraceEventBean({"ts": 10, "dur": 1, "name": "c"}),
            ]
            for even in events:
                even.set_id(even.name)
            return_values = [0, 0, 1, 1, 2, 2, 2]
            root_node = ProfNode(TraceEventBean({}))
            root_node.reset_child_nodes([ProfNode(event) for event in events])
            builder._update_step_info(root_node)
            for index, node in enumerate(root_node.child_nodes):
                self.assertEqual(node.step_id, None)
                self.assertEqual(node.micro_step_id, return_values[index])
