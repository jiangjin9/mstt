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
        self.slow_data = []
        self.slow_rank = []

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
                self.slow_data.append(run_time_value)
                self.slow_rank.append(self.get_key(self.run_time, run_time_value))

        # 判断是否存在问题
        if max_ratio > Constant.RATIO_THRESHOLD:
            isproblem = True
        else:
            isproblem = False

        return self.slow_rank, self.slow_data, max_ratio, isproblem
    
    def bandwidth_analyze(self):
        if not self.run_time:
            logging.ERROR("Running time is undefined.")
            return None

        try:
            mean_value = sum(self.run_time) / len(self.run_time)
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter is undefined.") from e
        try:
            min_ratio = (min(self.run_time) - mean_value) / mean_value
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter has value of zero.") from e
        
        for indx, run_time_value in enumerate(self.run_time):
            if run_time_value < mean_value * (1 - Constant.RATIO_THRESHOLD):
                self.slow_data.append(run_time_value)
                self.slow_rank.append(indx)
        
        # 判断是否存在问题
        if min_ratio < Constant.RATIO_THRESHOLD:
            isproblem = True
        else:
            isproblem = False
        return self.slow_rank, self.slow_data, min_ratio, isproblem

    def bandwidth_host_device(self):
        if not self.run_time:
            logging.ERROR("Running time is undefined.")
            return None

        # 计算快慢差异
        try:
            mean_time = sum(self.run_time.values()) / len(self.run_time.values())
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter is undefined.") from e

        try:
            min_ratio = (mean_time - min(self.run_time.values())) / mean_time
        except ZeroDivisionError as e:
            raise RuntimeError("The input parameter has value of zero.") from e

        for run_time_value in self.run_time.values():
            if run_time_value < mean_time * (1 - Constant.BANDWIDTH_THRESHOLD):
                self.slow_data.append(run_time_value)
                self.slow_rank.append(self.get_key(self.run_time, run_time_value))

        # 判断是否存在问题
        if min_ratio > Constant.BANDWIDTH_THRESHOLD:
            isproblem = True
        else:
            isproblem = False

        return self.slow_rank, self.slow_data, min_ratio, isproblem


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