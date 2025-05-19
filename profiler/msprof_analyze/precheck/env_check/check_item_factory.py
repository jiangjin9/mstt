# Copyright (c) 2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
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
from msprof_analyze.precheck.env_check.environment_variable_check import EnvironmentVariableCheck
from msprof_analyze.precheck.env_check.python_library_check import PythonLibraryCheck
from msprof_analyze.precheck.env_check.cpu_check import CPUCheck
from msprof_analyze.precheck.env_check.npu_check import NPUCheck
from msprof_analyze.precheck.env_check.communication_check import CommunicationCheck
from msprof_analyze.precheck.env_check.io_check import IOCheck
from msprof_analyze.precheck.env_check.hostdevicebandwidth_check import HostDeviceBandwidthCheck

HARDWARE_CHECK_LIST = [
    CPUCheck,
    NPUCheck,
    CommunicationCheck,
    IOCheck,
    HostDeviceBandwidthCheck,
]

SOFTWARE_CHECK_LIST = [
    EnvironmentVariableCheck,
    PythonLibraryCheck,
]


class CheckItemFactory:
    CHECK_ITEMS = {
        check_item.CHECK_TYPE: check_item
        for check_item in SOFTWARE_CHECK_LIST + HARDWARE_CHECK_LIST
    }

    @staticmethod
    def get_check_item(check_type: str) -> list:
        if check_type == "all":
            return SOFTWARE_CHECK_LIST + HARDWARE_CHECK_LIST
        if check_type == "software":
            return SOFTWARE_CHECK_LIST
        if check_type == "hardware":
            return HARDWARE_CHECK_LIST
        check_type_list = check_type.split("|")
        check_items = []
        for check_type in check_type_list:
            check_item = CheckItemFactory.CHECK_ITEMS.get(check_type)
            if not check_item:
                continue
            check_items.append(check_item)
        return check_items
