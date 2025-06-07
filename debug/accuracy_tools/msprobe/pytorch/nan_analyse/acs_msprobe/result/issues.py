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

from enum import Enum


class IssueType(Enum):
    HARDWARE_ISSUE = "Hardware issue: silent data correction (SDC) happens."
    DIST_API_ISSUE = "Software issue: unexpected communication api behavior."
    COMPUTE_API_ISSUE = "Software issue: unexpected compute api behavior."
    VERSION_ISSUE = "Version issue: software version mismatch."
    EMPTY_ISSUE = "N/A"
    COMPARE_ISSUE = "Match issue: unexpected difference from the benchmark."
    UNEXPECTED_INPUT_ISSUE = ("Unexpected input issue: current api input is abnormal and need to double "
                              "check whether it occur in the first time.")


class ExceptionInfo:
    UNCOVERED_INIT_ISSUE = "Uncovered abnormal initial input "


class ConfidenceEnum(Enum):
    VERY_HIGH = 1.0
    HIGH = 0.8
    MEDIUM = 0.6
    LOW = 0.4
    ZERO = 0.0
