# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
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

import enum
from collections import OrderedDict

# log
DEFAULT_LOG_LEVEL = "WARNING"
ADVISOR_LOG_LEVEL = "ADVISOR_LOG_LEVEL"

# file
API_DUMP_JSON_FILE_NAME = "dump.json"
API_STACK_JSON_FILE_NAME = "stack.json"

FORWARD_FLAG = "forward"
BACKWARD_FLAG = "backward"
INPUT_FLAG = "input"
OUTPUT_FLAG = "output"
DISTRIBUTED = "Distributed"


# torch
TORCH_PROCESS_GROUP = "torch.ProcessGroup"
TORCH_DISTRIBUTED_PROCESS_GROUP = "torch.distributed.ProcessGroup"
VALID_TORCH_GROUP = [TORCH_PROCESS_GROUP, TORCH_DISTRIBUTED_PROCESS_GROUP]
TORCH_GROUP_RANKS = "group_ranks"
TORCH_GLOBAL_RANKS = "global_ranks"
TORCH_GROUP_ID = "group_id"

# threshold
MINIMUM_ABS_THRESHOLD = 1e-3
MAXIMUM_ABS_THRESHOLD = 1e3

DELIMITER = "."
CMP_REL_TOL = 0.5
CMP_ABS_TOL = 0.1

DTYPE_CLASS_INT = "<class 'int'>"
DTYPE_CLASS_FLOAT = "<class 'float'>"
PYTORCH = "pytorch"


class DISTRIBUTEDENUM(enum.Enum):
    ALL_TO_ALL = "all_to_all_single"
    ALL_GATHER_BASE = "_all_gather_base"
    ALL_GATHER = "all_gather"
    ALL_GATHER_INTO_TENSOR = "all_gather_into_tensor"
    ALL_REDUCE = "all_reduce"
    REDUCE_SCATTER_BASE = "_reduce_scatter_base"
    REDUCE_SCATTER_TENSOR = "reduce_scatter_tensor"
    REDUCE = "reduce"
    GATHER = "gather"
    SCATTER = "scatter"
    BROADCAST = "broadcast"
    IRECV = "irecv"
    ISEND = "isend"
    RECV = "recv"
    SEND = "send"


class COMPUTEENUM(enum.Enum):
    NORMAL_INPUT_ABNORMAL_OUTPUT = "normal_input_abnormal_output"


DIST_MAPPING = OrderedDict(
    base_distributed_handler=[
        DISTRIBUTEDENUM.ALL_TO_ALL.value,
        DISTRIBUTEDENUM.ALL_GATHER.value,
        DISTRIBUTEDENUM.ALL_GATHER_BASE.value,
        DISTRIBUTEDENUM.ALL_GATHER_INTO_TENSOR.value,
        DISTRIBUTEDENUM.REDUCE_SCATTER_BASE.value,
        DISTRIBUTEDENUM.REDUCE_SCATTER_TENSOR.value
    ],
    broadcast_handler=[
        DISTRIBUTEDENUM.BROADCAST.value
    ],
    all_reduce_handler=[
        DISTRIBUTEDENUM.ALL_REDUCE.value
    ],
    scatter_handler=[
        DISTRIBUTEDENUM.SCATTER.value
    ],
    gather_handler=[
        DISTRIBUTEDENUM.GATHER.value
    ],
    reduce_handler=[
        DISTRIBUTEDENUM.REDUCE.value
    ]
)