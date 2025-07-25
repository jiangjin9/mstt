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

import numpy as np

from msprobe.base import Component, ProducerComp
from msprobe.core.base import BaseDumper
from msprobe.core.components.dumper_offline_model import OfflineModelActuatorComp
from msprobe.core.dump import OnnxModelActuator
from msprobe.utils.constants import CompConst, DumpConst, MsgConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.hijack import ActionType, hijacker
from msprobe.utils.io import load_npy_from_buffer

_ONNX_DTYPE = {1: np.float32, 2: np.float64}
_SECOND_CALL = 1
_FIRST_PARAM = 0


@Component.register(CompConst.ONNX_ACTUATOR_COMP)
class OnnxActuatorComp(OfflineModelActuatorComp):
    def __init__(self, priority, model_path, input_shape, input_path, **kwargs):
        super().__init__(priority)
        self.actuator = OnnxModelActuator(model_path, input_shape, input_path, **kwargs)

    def activate(self, *args, **kwargs):
        self.actuator.load_model()
        inputs_tensor_info = self.actuator.get_input_tensor_info()
        input_map = self.actuator.get_inputs_data(inputs_tensor_info)
        uninfer_model_path = self.actuator.export_uninfer_model()
        _ = self.actuator.infer(uninfer_model_path, input_map)


@Component.register(CompConst.ONNX_DUMPER_COMP)
class OnnxDumperComp(ProducerComp, BaseDumper):
    def __init__(self, priority, data_mode):
        ProducerComp.__init__(self, priority)
        BaseDumper.__init__(self, data_mode)
        self.output_list = []
        self.origin_model = None
        self.model_session = None

    def activate(self, *args, **kwargs):
        self.register_hook()

    def deactivate(self, *args, **kwargs):
        self.release_hook()

    def register_hook(self):
        self.handler_session = hijacker(
            stub=self._capture_model_session,
            module="onnxruntime",
            cls="InferenceSession",
            function="__init__",
            action=ActionType.PRE_HOOK,
            priority=10,
        )
        self.handler.append(self.handler_session)
        self.handler.append(
            hijacker(
                stub=self._capture_input_map,
                module="onnxruntime",
                cls="InferenceSession",
                function="run",
                action=ActionType.PRE_HOOK,
                priority=10,
            )
        )
        self.handler.append(
            hijacker(
                stub=self._capture_output_list,
                module="onnxruntime",
                cls="InferenceSession",
                function="run",
                action=ActionType.POST_HOOK,
                priority=20,
            )
        )
        self.handler.append(
            hijacker(
                stub=self._capture_origin_model,
                module="onnx",
                function="load_model",
                action=ActionType.POST_HOOK,
                priority=20,
            )
        )

    def load_data(self):
        if self._data_iter is None:
            self._get_model_session()
            self._get_input_output_map()
            self._data_iter = self._summ_dump_data()
        try:
            return next(self._data_iter)
        except StopIteration:
            return None

    def _get_output_map(self):
        res_idx = 0
        for node in self.origin_model.graph.node:
            for node_output in node.output:
                self.output_map[node_output] = self.output_list[res_idx]
                res_idx += 1

    def _augment_input_map(self):
        for temp in self.origin_model.graph.initializer:
            npy_data = load_npy_from_buffer(temp.raw_data, _ONNX_DTYPE.get(temp.data_type), temp.dims)
            self.input_map[temp.name] = npy_data
        self.input_map = {**self.input_map, **self.output_map}

    def _get_input_output_map(self):
        self._get_output_map()
        self._augment_input_map()

    def _summ_dump_data(self):
        net_output_nodes = [item.name for item in self.model_session.get_outputs()]
        for node in self.origin_model.graph.node:
            self.data_for_save.setdefault(node.name, {})
            if any(x in self.data_mode for x in DumpConst.INPUT_ALL):
                input_data = self.through_nodes(node.input, node.name, DumpConst.INPUT_ARGS, self.input_map)
                for item in input_data:
                    yield item, net_output_nodes
            if any(x in self.data_mode for x in DumpConst.OUTPUT_ALL):
                output_data = self.through_nodes(node.output, node.name, DumpConst.OUTPUT_ARGS, self.output_map)
                for item in output_data:
                    yield item, net_output_nodes

    def _get_model_session(self):
        try:
            self.model_session = self.handler_session.call_data.get(_SECOND_CALL).get("args")[_FIRST_PARAM]
        except Exception as e:
            raise MsprobeException(
                MsgConst.VALUE_NOT_FOUND, "The hook function failed to capture the model_session."
            ) from e

    def _capture_model_session(self, *args, **kwargs):
        return args, kwargs

    def _capture_input_map(self, *args, **kwargs):
        self.input_map = args[2]
        return args, kwargs

    def _capture_output_list(self, output, *args, **kwargs):
        self.output_list = output
        return output

    def _capture_origin_model(self, origin_model, *args, **kwargs):
        self.origin_model = origin_model
        return origin_model
