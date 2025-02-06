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

from profiler.prof_exports.base_stats_export import BaseStatsExport
from profiler.cluster_analyse.common_func.db_manager import DBManager
from profiler.prof_common.constant import Constant
from profiler.prof_common.logger import get_logger

logger = get_logger()

FILTER_TABLES = ["MatMulV3", "MatMulV2", "GroupedMatmul", "FlashAttentionScore", "FlashAttentionScoreGrad"]
values_str = ', '.join([f"'{op_type}'" for op_type in FILTER_TABLES])

OP_QUERY = f"""
SELECT COMPUTE_TASK_INFO.*
FROM COMPUTE_TASK_INFO
    WHERE 
        opType IN (
            SELECT
                id
            FROM
                STRING_IDS
            WHERE
                value IN ({values_str})
        )
"""

TASK_QUERY = """
SELECT TASK.*
FROM TASK
INNER JOIN COMPUTE_TASK_INFO 
ON TASK.globalTaskId = COMPUTE_TASK_INFO.globalTaskId;
"""

CANN_QUERY = """
WITH all_connection_ids AS (
    SELECT connectionId
    FROM TASK
    UNION
    SELECT connectionId
    FROM COMMUNICATION_OP
)

SELECT CANN_API.*
FROM CANN_API
INNER JOIN all_connection_ids 
ON CANN_API.connectionId = all_connection_ids.connectionId;
"""

PYTORCH_QUERY = """
WITH all_connection_ids AS (
    SELECT connectionId
    FROM TASK
    UNION
    SELECT connectionId
    FROM COMMUNICATION_OP
)

SELECT PYTORCH_API.*
FROM PYTORCH_API

INNER JOIN all_connection_ids 
ON PYTORCH_API.connectionId = all_connection_ids.connectionId;
"""


class OPFilter(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name)
        self._query = OP_QUERY


class TaskFilter(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name)
        self._query = TASK_QUERY


class CANNFilter(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name)
        self._query = CANN_QUERY


class PYTORCHFilter(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name)
        self._query = PYTORCH_QUERY