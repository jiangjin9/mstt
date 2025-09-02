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

HOST_MSTX_QUERY = '''
SELECT
    MSG_IDS.value AS "msg",
    DOMAIN_IDS.value AS "domain",
    MSTX_EVENTS.startNs AS "cann_start_ts",
    MSTX_EVENTS.endNs AS "cann_end_ts",
    MSTX_EVENTS.globalTid AS "tid",
    (SELECT hostUid FROM HOST_INFO LIMIT 1) AS "host_uid",
    (SELECT id FROM NPU_INFO LIMIT 1) AS "device_id"
FROM
    MSTX_EVENTS
LEFT JOIN
    STRING_IDS AS MSG_IDS
    ON MSTX_EVENTS.message = MSG_IDS.id
LEFT JOIN
    STRING_IDS AS DOMAIN_IDS
    ON MSTX_EVENTS.domainId = DOMAIN_IDS.id
ORDER BY
    MSTX_EVENTS.startNs
    '''


class MstxHostExport(BaseStatsExport):

    def __init__(self, db_path, recipe_name):
        super().__init__(db_path, recipe_name)
        self._query = HOST_MSTX_QUERY
