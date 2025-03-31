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
import logging
import time
import torch_npu
from msprof_analyze.precheck.common.constant import Constant


class TimeAnalyze():
    def __init__(self, run_time):
        self.run_time = run_time

    @staticmethod
    def get_key(dictionary, value):
        for key, val in dictionary.items():
            if val == value:
                return key
        return None

    def time_analyze(self):
        if not self.run_time:
            logging.ERROR("Running time is undefined.")
            return None
        
        slow_rank = None
        slow_time = None
        mean_time = 0
        max_ratio = 0
        
        # 耗时极值编号和数据
        slow_time = []
        slow_rank = []

        # 计算快慢差异
        try:
            mean_time = sum(self.run_time.values()) / len(self.run_time.values())
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter is undefined.") from e
        
        try:
            max_ratio = (max(self.run_time.values()) - mean_time) / mean_time
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter has value of zero.") from e
        
        for run_time_value in self.run_time.values():
            if run_time_value > mean_time * (1 + Constant.RATIO_THRESHOLD):
                slow_time.append(run_time_value)
                slow_rank.append(self.get_key(self.run_time, run_time_value))

        # 判断是否存在问题
        if max_ratio > Constant.RATIO_THRESHOLD:
            isproblem = True
        else:
            isproblem = False

        return slow_rank, slow_time, max_ratio, isproblem
    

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