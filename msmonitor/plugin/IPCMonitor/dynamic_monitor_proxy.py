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

import sys
import os
import importlib
from .singleton import Singleton

so_path = os.path.join(os.path.dirname(__file__), "lib64")
sys.path.append(os.path.realpath(so_path))
ipcMonitor_C_module = importlib.import_module("IPCMonitor_C")


@Singleton
class PyDynamicMonitorProxy:

    def init_dyno(self, npuId: int):
        return ipcMonitor_C_module.init_dyno(npuId)

    def poll_dyno(self):
        return ipcMonitor_C_module.poll_dyno()

    def enable_dyno_npu_monitor(self, config_map: dict):
        ipcMonitor_C_module.enable_dyno_npu_monitor(config_map)

    def finalize_dyno(self):
        ipcMonitor_C_module.finalize_dyno()

    def start_mspti_monitor(self, flush_interval=30):
        ipcMonitor_C_module.start_mspti_monitor(flush_interval)
    
    def stop_mspti_monitor(self):
        ipcMonitor_C_module.stop_mspti_monitor()
