# Copyright (c) 2024 Huawei Technologies Co., Ltd
# All rights reserved.
#
# Licensed under the BSD 3-Clause License  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://opensource.org/licenses/BSD-3-Clause
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import os
import stat

class Constant:
    RANK_ID = "RANK_ID"
    OP_TYPE = "OP_TYPE"
    E2E_TIME = "E2E_TIME(ms)"
    TOTAL_TIME = "TOTAL_TIME(ms)"
    FREE_TIME = "FREE_TIME(ms)"
    MAX_TIME = "MAX_TIME(ms)"
    MIN_TIME = "MIN_TIME(ms)"
    SIZE = "SIZE(GB)"
    BANDWIDTH = "BANDWIDTH(GB/s)"
    BANDWIDTH_BENCHMARK = "BANDWIDTH_BENCHMARK"
    COUNT = "COUNT"
    BYTE_SIZE = 1024#好像没用到
    MILLI_SECOND = 1000
    DATA_LEN = 8192 
    NA = "N/A"
    BANDWIDTH_RATIO = 0.9
    WRITE_MODES = stat.S_IWUSR | stat.S_IRUSR | stat.S_IRGRP
    WRITE_FLAGS = os.O_WRONLY | os.O_CREAT | os.O_APPEND