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

from msprobe.core.base import OfflineModelActuator
from msprobe.utils.constants import MsgConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.io import load_caffe_model
from msprobe.utils.log import logger


class CaffeModelActuator(OfflineModelActuator):
    def __init__(self, model_path, input_shape, input_path, **kwargs):
        super().__init__(model_path, input_shape, input_path, **kwargs)
        self.weight_path = kwargs.get("weight_path", "")
        if not self.weight_path:
            raise MsprobeException(
                MsgConst.REQUIRED_ARGU_MISSING,
                "When using Caffe for inference, a weight file (.caffemodel) is required.",
            )

    def load_model(self):
        self.model = load_caffe_model(self.model_path, self.weight_path)

    def get_input_tensor_info(self):
        inputs_tensor_info = []
        input_blob_names = list(self.model.blobs.keys())[: len(self.model.inputs)]
        for input_name in input_blob_names:
            tensor_data = self.model.blobs[input_name].data
            tensor_info = {"name": input_name, "shape": tuple(tensor_data.shape), "type": str(tensor_data.dtype)}
            inputs_tensor_info.append(tensor_info)
        logger.warning(
            "Caffe model doesn't support dynamic shapes and "
            "will use the input shape defined in the model for inference."
        )
        logger.info(f"Model input tensor info: {inputs_tensor_info}.")
        return inputs_tensor_info

    def infer(self, input_map):
        try:
            for input_name, input_data in input_map.items():
                np.copyto(self.model.blobs[input_name].data, input_data)
            return self.model.forward()
        except Exception as e:
            raise MsprobeException(
                MsgConst.CALL_FAILED, "Please check if the input shape or data matches the model requirements."
            ) from e
