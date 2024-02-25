# Copyright (c) 2023, Huawei Technologies Co., Ltd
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


class TablesConfig:
    DATA = {
        "CommAnalyzerTimeMap": [
            ("step", "TEXT, null"),
            ("type", "TEXT, null"),
            ("hccl_op_name", "TEXT, null"),
            ("group_name", "TEXT, null"),
            ("start_timestamp", "NUMERIC, null"),
            ("elapsed_time", "NUMERIC, null"),
            ("transit_time", "NUMERIC, null"),
            ("wait_time", "NUMERIC, null"),
            ("synchronization_time", "NUMERIC, null"),
            ("idle_time", "NUMERIC, null")
        ],
        "CommunicationGroupMap": [
            ("type", "TEXT, null"),
            ("rank_set", "TEXT, null")
        ]
    }
