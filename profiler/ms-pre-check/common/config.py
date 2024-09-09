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
from enum import Enum
from common.constant import Constant
from test_op.test_allreduce import TestAllReduce
from test_op.test_matmul import TestMatMul
from test_op.test_mul import TestMul
from test_op.test_allgather import TestAllGather    
from test_op.test_alltoall import TestAlltoAll
from test_op.test_reducescatter import TestReduceScatter

class OpLevel(Enum):
    MUL = 0
    MATMUL = 1
    ALL_REDUCE = 2
    REDUCE_SCATTER = 3
    ALL_GATHER = 4
    ALL_to_ALL = 5

class DataLevel(Enum):
    RANK_ID = 0
    E2E_TIME = 1
    TOTAL_TIME = 2 
    FREE_TIME = 3
    MAX_TIME = 4
    MIN_TIME = 5
    SIZE = 6
    BANDWIDTH = 7
    COUNT = 8
    
class Config:
    CHECK_LIST = {
        OpLevel.MUL: TestMul,
        OpLevel.MATMUL: TestMatMul,
        OpLevel.ALL_REDUCE: TestAllReduce,
        OpLevel.REDUCE_SCATTER: TestReduceScatter,
        OpLevel.ALL_GATHER: TestAllGather,
        OpLevel.ALL_to_ALL: TestAlltoAll,
    }
    
    BANDWIDTH_BENCHMARK_TABLE = {
        OpLevel.ALL_REDUCE.name: {
            2: 56.46223137,
            4: 56.35505051,
            8: 56.14190492,
            16: 55.38822694,
            32: 53.05167839,
            64: 48.87642871,
        },
        OpLevel.REDUCE_SCATTER.name: {
            2: 112.9244627 * Constant.BANDWIDTH_RATIO,
            4: 112.710101 * Constant.BANDWIDTH_RATIO,
            8: 112.2838098 * Constant.BANDWIDTH_RATIO,
            16: 110.7764539 * Constant.BANDWIDTH_RATIO,
            32: 106.1033568 * Constant.BANDWIDTH_RATIO,
            64: 97.75285743 * Constant.BANDWIDTH_RATIO,
        },
        OpLevel.ALL_GATHER.name: {
            2: 112.9244627 * Constant.BANDWIDTH_RATIO,
            4: 112.710101 * Constant.BANDWIDTH_RATIO,
            8: 112.2838098 * Constant.BANDWIDTH_RATIO,
            16: 110.7764539 * Constant.BANDWIDTH_RATIO,
            32: 106.1033568 * Constant.BANDWIDTH_RATIO,
            64: 97.75285743 * Constant.BANDWIDTH_RATIO,
            
        },
        OpLevel.ALL_to_ALL.name: {
            2: 29.264 * Constant.BANDWIDTH_RATIO,
            4: 22.476 * Constant.BANDWIDTH_RATIO,
            8: 20.109 * Constant.BANDWIDTH_RATIO,
            16: 19.048 * Constant.BANDWIDTH_RATIO,
            32: 18.455 * Constant.BANDWIDTH_RATIO,
            64: 17.974 * Constant.BANDWIDTH_RATIO, 
        
        },
        
        
    }