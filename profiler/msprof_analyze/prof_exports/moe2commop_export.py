# Copyright (c) 2024, Huawei Technologies Co., Ltd.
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

from msprof_analyze.prof_exports.base_stats_export import BaseStatsExport

QUERY_COMM_INFO = """
SELECT
    NAME_IDS.id AS "id",
    NAME_IDS.value AS "FuncName",
    TASK.startNs,
    Task.endNs,
    Task.connectionId,
    round(TASK.endNs - TASK.startNs) AS "Duration"
FROM
    COMMUNICATION_SCHEDULE_TASK_INFO
JOIN
    TASK
    ON COMMUNICATION_SCHEDULE_TASK_INFO.globalTaskId = TASK.globalTaskId
LEFT JOIN
    STRING_IDS AS NAME_IDS
    on NAME_IDS.id = COMMUNICATION_SCHEDULE_TASK_INFO.name
    WHERE NAME_IDS.value like "Moe%"
    """

QUERY_MAX_STRING_ID = """
SELECT
    MAX(id) AS max_id
FROM
    STRING_IDS
    """

QUERY_MAX_OP_ID = """
SELECT
    MAX(opId) AS max_opId
FROM
    COMMUNICATION_OP
    """


class Moe2CommopExport(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name, step_range={})
        self._query = QUERY_COMM_INFO


class MoeMaxStringIdsExport(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name, step_range={})
        self._query = QUERY_MAX_STRING_ID


class MoeMaxCommOpIdExport(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name, step_range={})
        self._query = QUERY_MAX_OP_ID
