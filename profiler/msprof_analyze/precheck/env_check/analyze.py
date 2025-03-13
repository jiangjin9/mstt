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
import logging
import torch_npu
from msprof_analyze.precheck.common.constant import Constant


class TimeAnalyze():
    def __init__(self, time_data):
        self.time_data = time_data

    def time_analyze(self):
        if not self.time_data:
            logging.ERROR("Running time is empty.")
            return None, None, None, None
        
        time_list = list(self.time_data.values())
        slow_rank = None
        slow_time = None
        mean_time = 0
        max_ratio = 0
        
        # 耗时极值编号和数据
        slow_time = max(time_list)
        slow_rank = max(self.time_data, key=self.time_data.get)

        # 计算快慢差异
        try:
            mean_time = sum(time_list) / len(time_list)
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter is undefined.") from e
        
        try:
            max_ratio = (slow_time - mean_time) / mean_time
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter has value of zero.") from e

        # 判断是否存在问题
        if max_ratio > Constant.RATIO_THRESHOLD:
            isproblem = True
        else:
            isproblem = False

        return slow_rank, slow_time, max_ratio, isproblem




class Timer:
    """计时器"""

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