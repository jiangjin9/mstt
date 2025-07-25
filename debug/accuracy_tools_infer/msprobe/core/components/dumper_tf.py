# Copyright (c) 2025-2025 Huawei Technologies Co., Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from msprobe.base import BaseComponent, Component, ProducerComp
from msprobe.core.base import BaseDumper
from msprobe.core.components.dumper_offline_model import OfflineModelActuatorComp
from msprobe.core.dump import FrozenGraphActuatorCPU, FrozenGraphActuatorNPU
from msprobe.utils.constants import CompConst, DumpConst
from msprobe.utils.env import evars
from msprobe.utils.hijack import ActionType, hijacker
from msprobe.utils.log import logger
from msprobe.utils.toolkits import get_net_output_nodes_from_graph_def


@Component.register(CompConst.FROZEN_GRAPH_ACTUATOR_COMP_CPU)
class FrozenGraphActuatorCompCPU(OfflineModelActuatorComp):
    def __init__(self, priority, model_path, input_shape, input_path, **kwargs):
        super().__init__(priority)
        self.actuator = FrozenGraphActuatorCPU(model_path, input_shape, input_path, **kwargs)

    def activate(self, *args, **kwargs):
        self.actuator.load_model()
        inputs_tensor_info = self.actuator.get_input_tensor_info()
        input_map = self.actuator.get_inputs_data(inputs_tensor_info)
        _ = self.actuator.infer(input_map)


@Component.register(CompConst.FROZEN_GRAPH_DUMPER_COMP_CPU)
class FrozenGraphDumperCompCPU(ProducerComp, BaseDumper):
    def __init__(self, priority, data_mode):
        ProducerComp.__init__(self, priority)
        BaseDumper.__init__(self, data_mode)
        self.graph_def = None
        self.infer_output = []
        self.tf_ops = []

    def activate(self, *args, **kwargs):
        self.register_hook()

    def deactivate(self, *args, **kwargs):
        self.release_hook()

    def register_hook(self):
        self.handler.append(
            hijacker(
                stub=self._capture_graph_def,
                module="tensorflow.python.framework.importer",
                function="_import_graph_def_internal",
                action=ActionType.PRE_HOOK,
                priority=20,
            )
        )
        self.handler.append(
            hijacker(
                stub=self._capture_tf_ops,
                module="tensorflow.python.client.session",
                cls="Session",
                function="run",
                action=ActionType.PRE_HOOK,
                priority=20,
            )
        )
        self.handler.append(
            hijacker(
                stub=self._capture_output,
                module="tensorflow.python.client.session",
                cls="Session",
                function="run",
                action=ActionType.POST_HOOK,
                priority=25,
            )
        )

    def load_data(self):
        if self._data_iter is None:
            self._get_input_output_map()
            self._data_iter = self._summ_dump_data()
        try:
            return next(self._data_iter)
        except StopIteration:
            return None

    def _get_input_output_map(self):
        self._get_output_map()
        self._get_input_map()

    def _get_output_map(self):
        self.output_map = {tensor.name: result for tensor, result in zip(self.tf_ops, self.infer_output)}

    def _get_input_map(self):
        node_names = [tensor.op.name for tensor in self.tf_ops]
        for idx, node_name in enumerate(node_names):
            for input_tensor in self.tf_ops[idx].op.inputs:
                input_data = self.output_map.get(input_tensor.name)
                if input_data is None:
                    logger.warning(f"Input {input_tensor.name} for {node_name} not found.")
                    continue
                self.input_map[input_tensor.name] = input_data

    def _summ_dump_data(self):
        net_output_nodes = get_net_output_nodes_from_graph_def(self.graph_def)
        for node in self.tf_ops:
            self.data_for_save.setdefault(node.name, {})
            if any(x in self.data_mode for x in DumpConst.INPUT_ALL):
                input_data = self.through_nodes(node.op.inputs, node.name, DumpConst.INPUT_ARGS, self.input_map)
                for item in input_data:
                    yield item, net_output_nodes
            if any(x in self.data_mode for x in DumpConst.OUTPUT_ALL):
                output_data = self.through_nodes(node.op.outputs, node.name, DumpConst.OUTPUT_ARGS, self.output_map)
                for item in output_data:
                    yield item, net_output_nodes

    def _capture_graph_def(self, *args, **kwargs):
        self.graph_def = args[0]
        return args, kwargs

    def _capture_tf_ops(self, *args, **kwargs):
        self.tf_ops = args[1]
        return args, kwargs

    def _capture_output(self, output, *args, **kwargs):
        self.infer_output = output
        return output


@Component.register(CompConst.FROZEN_GRAPH_ACTUATOR_COMP_NPU)
class FrozenGraphActuatorCompNPU(OfflineModelActuatorComp):
    def __init__(self, priority, model_path, input_shape, input_path, **kwargs):
        super().__init__(priority)
        self.actuator = FrozenGraphActuatorNPU(model_path, input_shape, input_path, **kwargs)

    def activate(self, *args, **kwargs):
        self.actuator.load_model()
        inputs_tensor_info = self.actuator.get_input_tensor_info()
        input_map = self.actuator.get_inputs_data(inputs_tensor_info)
        _ = self.actuator.infer(input_map)
        self.actuator.convert_txt2json()


@Component.register(CompConst.FROZEN_GRAPH_SET_GE_COMP_NPU)
class FrozenGraphSetGECompNPU(BaseComponent):
    def __init__(self, priority, work_path, dump_ge_graph, dump_graph_level, dump_graph_path):
        super().__init__(priority)
        self.work_path = work_path
        self.dump_ge_graph = dump_ge_graph
        self.dump_graph_level = dump_graph_level
        self.dump_graph_path = dump_graph_path

    def activate(self, *args, **kwargs):
        evars.set(DumpConst.ENVVAR_ASCEND_WORK_PATH, self.work_path)
        evars.set(DumpConst.ENVVAR_DUMP_GE_GRAPH, self.dump_ge_graph)
        evars.set(DumpConst.ENVVAR_DUMP_GRAPH_LEVEL, self.dump_graph_level)
        evars.set(DumpConst.ENVVAR_DUMP_GRAPH_PATH, self.dump_graph_path)
