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


import time
import torch_npu


class Timer:
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.delta = 0

    def start(self):
        self.start_time = torch_npu.npu.Event(enable_timing=True)
        self.end_time = torch_npu.npu.Event(enable_timing=True)
        self.start_time.record()

    def stop(self):
        self.end_time.record()
        torch_npu.npu.synchronize()
        self.delta = self.start_time.elapsed_time(self.end_time) / 1000