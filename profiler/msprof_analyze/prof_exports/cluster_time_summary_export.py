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

from msprof_analyze.prof_common.db_manager import DBManager
from msprof_analyze.prof_exports.base_stats_export import BaseStatsExport


class CommunicationTimeExport(BaseStatsExport):
    QUERY = """
        SELECT 
        rdm.rankid AS rank,
        si.value AS groupName,
        (co.endNs - co.startNs) / 1000.0 AS communication_time,
        sii.value AS opName,
        step_time.id AS step
        FROM 
        COMMUNICATION_OP co 
        CROSS JOIN 
        RANK_DEVICE_MAP rdm 
        JOIN 
        STRING_IDS si ON co.groupName = si.id
        JOIN
        STRING_IDS sii ON co.opName = sii.id
        LEFT JOIN STEP_TIME step_time
        ON co.startNs >= step_time.startNs
        AND co.endNs <= step_time.endNs
        """

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name)
        self._query = self.QUERY


class MemoryAndDispatchTimeExport(BaseStatsExport):
    QUERY = """

    WITH 
        computing AS (
            SELECT TASK.startNs, TASK.endNs, CANN_API.startNs as apiStartNs, 0 AS type
            FROM COMPUTE_TASK_INFO
            JOIN TASK
                ON COMPUTE_TASK_INFO.globalTaskId = TASK.globalTaskId
                AND TASK.startNs != TASK.endNs
            JOIN CANN_API
                ON CANN_API.connectionId = TASK.connectionId
        ),
        communication AS (
            SELECT COMMUNICATION_OP.startNs, COMMUNICATION_OP.endNs, CANN_API.startNs as apiStartNs, 1 AS type
            FROM COMMUNICATION_OP
            JOIN CANN_API
                ON CANN_API.connectionId = COMMUNICATION_OP.connectionId
        ),
        memory AS (
            SELECT TASK.startNs, TASK.endNs, TASK.startNs as apiStartNs, 4 AS type
            FROM TASK
            WHERE
                taskType = (
                    SELECT id
                    FROM STRING_IDS
                    WHERE value='MEMCPY_ASYNC'
                )
        ),
        overlap AS (
            SELECT startNs, endNs, apiStartNs, type
            FROM computing
            UNION ALL
            SELECT startNs, endNs, apiStartNs, type
            FROM communication
            UNION ALL
            SELECT startNs, endNs, apiStartNs, type
            FROM memory
        )
    SELECT
        overlap.startNs AS start,
        overlap.endNs AS end,
        (overlap.startNs - overlap.apiStartNs) / 1000.0 AS dispatch,
        overlap.type,
        step_time.id AS step
    FROM overlap
    LEFT JOIN STEP_TIME step_time
        ON overlap.apiStartNs >= step_time.startNs
        AND overlap.apiStartNs <= step_time.endNs
    ORDER BY overlap.startNs, overlap.endNs
    """

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name)
        self._query = self.QUERY
        self.mode = None
