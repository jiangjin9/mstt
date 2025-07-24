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

from msprobe.base import Component
from msprobe.core.components.dumper_offline_model import OfflineModelActuatorComp
from msprobe.core.dump import OmModelActuator
from msprobe.core.dump.acl_manager import acl_device_manager
from msprobe.utils.constants import CompConst


@Component.register(CompConst.OM_ACTUATOR_COMP)
class OmActuatorComp(OfflineModelActuatorComp):
    def __init__(self, priority, model_path, input_shape, input_path, **kwargs):
        super().__init__(priority)
        self.actuator = OmModelActuator(model_path, input_shape, input_path, **kwargs)
        self.acl_resource_manager = acl_device_manager.get_acl_resource_manager(kwargs.get("rank", 0))

    def activate(self, *args, **kwargs):
        self.acl_resource_manager.initialize()
        self.actuator.load_model()
        inputs_tensor_info = self.actuator.get_input_tensor_info()
        input_map = self.actuator.get_inputs_data(inputs_tensor_info, is_byte_data=True)
        self.actuator.infer(input_map)
        self.actuator.convert_om2json()
