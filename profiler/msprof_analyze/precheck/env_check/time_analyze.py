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


class TimeAnalyze():
    def __init__(self, time):
        self.time = time

    def time_analyze(self):
        if not self.time:
            return "Error: self.time is undefined."
        
        slow_rank = None
        slow_time = None
        mean_time = 0
        max_ratio = 0

        time = list(self.time.values())
        # 耗时极值编号和数据
        slow_time = max(time)
        slow_rank = max(self.time, key=self.time.get)

        # 计算快慢差异
        mean_time = sum(time) / len(time)
        max_ratio = (slow_time - mean_time) / mean_time

        # 判断是否存在问题
        ratio_threshold = 0.05
        if max_ratio > ratio_threshold:
            isproblem = True
        else:
            isproblem = False

        return slow_rank, slow_time, max_ratio, isproblem