# Copyright (c) 2023, Huawei Technologies Co., Ltd.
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


class CommunicationTimeInfo:
    """
    The class represents a Communication Time Info object
    """
    rank_set: str = ""
    step: str = ""
    rank_id: int = 0
    type: str = ""
    hccl_op_name: str = ""
    group_name: str = ""
    start_timestamp: float = 0.0
    elapse_time: float = 0.0
    transit_time: float = 0.0
    wait_time: float = 0.0
    synchronization_time: float = 0.0
    idle_time: float = 0.0
    synchronization_time_ratio: float = 0.0
    wait_time_ratio: float = 0.0
