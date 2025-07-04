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

from msprobe.base import Component, ProducerComp
from msprobe.core.base import BaseDumper
from msprobe.core.components.dumper_offline_model import OfflineModelActuatorComp
from msprobe.core.dump import CaffeModelActuator
from msprobe.utils.constants import CompConst, DumpConst, MsgConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.hijack import ActionType, hijacker


@Component.register(CompConst.CAFFE_ACTUATOR_COMP)
class CaffeActuatorComp(OfflineModelActuatorComp):
    def __init__(self, priority, model_path, input_shape, input_path, **kwargs):
        super().__init__(priority)
        self.actuator = CaffeModelActuator(model_path, input_shape, input_path, **kwargs)

    def activate(self, *args, **kwargs):
        self.actuator.load_model()
        inputs_tensor_info = self.actuator.get_input_tensor_info()
        input_map = self.actuator.get_inputs_data(inputs_tensor_info)
        _ = self.actuator.infer(input_map)


@Component.register(CompConst.CAFFE_DUMPER_COMP)
class CaffeDumperComp(ProducerComp, BaseDumper):
    def __init__(self, priority, data_mode):
        ProducerComp.__init__(self, priority)
        BaseDumper.__init__(self, data_mode)
        self.caffe_net = None

    def activate(self, *args, **kwargs):
        self.register_hook()

    def deactivate(self, *args, **kwargs):
        self.release_hook()

    def register_hook(self):
        self.handler.append(
            hijacker(stub=self._capture_caffe_net, module="caffe", function="Net", action=ActionType.POST_HOOK)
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
        self._augment_input_map()

    def _summ_dump_data(self):
        net_output_nodes = self.caffe_net.outputs
        for layer_name in self.caffe_net.blobs.keys():
            self.data_for_save.setdefault(layer_name, {})
            if any(x in self.data_mode for x in DumpConst.INPUT_ALL):
                input_data = self.through_nodes(
                    self.caffe_net.bottom_names.get(layer_name), layer_name, DumpConst.INPUT_ARGS, self.input_map
                )
                for item in input_data:
                    yield item, net_output_nodes
            if any(x in self.data_mode for x in DumpConst.OUTPUT_ALL):
                output_data = self.through_nodes(
                    self.caffe_net.top_names.get(layer_name), layer_name, DumpConst.OUTPUT_ARGS, self.output_map
                )
                for item in output_data:
                    yield item, net_output_nodes

    def _augment_input_map(self):
        for layer_name, param in self.caffe_net.params.items():
            if len(param) != 2:
                raise MsprobeException(
                    MsgConst.REQUIRED_ARGU_MISSING,
                    f"The current layer ({layer_name})'s input does not include weights and biases.",
                )
            self.input_map[f"{layer_name}_weight"] = param[0].data
            self.input_map[f"{layer_name}_bias"] = param[1].data
            self.caffe_net.bottom_names.get(layer_name).append(f"{layer_name}_weight")
            self.caffe_net.bottom_names.get(layer_name).append(f"{layer_name}_bias")
        self.input_map = {**self.input_map, **self.output_map}

    def _get_output_map(self):
        for layer_name, blob in self.caffe_net.blobs.items():
            self.output_map[layer_name] = blob.data

    def _capture_caffe_net(self, ret, *args, **kwargs):
        self.caffe_net = ret
        return ret
