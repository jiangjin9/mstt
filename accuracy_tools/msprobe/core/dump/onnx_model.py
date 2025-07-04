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

from msprobe.core.base import OfflineModelActuator
from msprobe.utils.constants import MsgConst, PathConst
from msprobe.utils.dependencies import dependent
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.io import load_onnx_model, load_onnx_session, save_onnx_model
from msprobe.utils.log import logger
from msprobe.utils.path import convert_bytes, get_basename_from_path, is_file, join_path


class OnnxModelActuator(OfflineModelActuator):
    def __init__(self, model_path, input_shape, input_path, **kwargs):
        super().__init__(model_path, input_shape, input_path, **kwargs)

    @staticmethod
    def infer(uninfer_model_path, input_map):
        model_session = load_onnx_session(uninfer_model_path)
        output_name = [node.name for node in model_session.get_outputs()]
        try:
            return model_session.run(output_name, input_map)
        except Exception as e:
            raise MsprobeException(
                MsgConst.CALL_FAILED, "Please check if the input shape or data matches the model requirements."
            ) from e

    def load_model(self):
        self.origin_model = load_onnx_model(self.model_path)
        self.model_session = load_onnx_session(self.model_path, self.kwargs.get("onnx_fusion_switch", True))

    def get_input_tensor_info(self):
        inputs_tensor_info = []
        for input_item in self.model_session.get_inputs():
            tensor_name, tensor_type, tensor_shape = (input_item.name, input_item.type, tuple(input_item.shape))
            tensor_shape_info = self.process_tensor_shape(tensor_name, tensor_type, tensor_shape)
            inputs_tensor_info.extend(tensor_shape_info)
        logger.info(f"Model input tensor info: {inputs_tensor_info}.")
        return inputs_tensor_info

    def export_uninfer_model(self):
        model_name = "inferential_" + get_basename_from_path(self.model_path)
        uninfer_model_path = join_path(self.dir_pool.get_model_dir(), model_name)
        if not is_file(uninfer_model_path):
            onnx = dependent.get("onnx")
            del self.origin_model.graph.output[:]
            for node in self.origin_model.graph.node:
                for tensor_name in node.output:
                    value_info = onnx.ValueInfoProto(name=tensor_name)
                    self.origin_model.graph.output.append(value_info)
            model_size = self.origin_model.ByteSize()
            logger.info(f"The size of the modified ONNX model to be saved is {convert_bytes(model_size)}.")
            if model_size < 0 or model_size > PathConst.SIZE_2G:
                logger.warning("The modified ONNX model size has exceeded 2GB, posing a risk of numerical overflow.")
            save_onnx_model(self.origin_model, uninfer_model_path)
            logger.info(f"The modified ONNX model has been successfully saved to {uninfer_model_path}.")
        return uninfer_model_path
