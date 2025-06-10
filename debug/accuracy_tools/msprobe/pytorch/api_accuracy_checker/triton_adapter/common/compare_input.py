# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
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


class PrecisionCompareInput:
    def __init__(self, compare_row, dtype, compare_column):
        self.row_npu = compare_row
        self.row_gpu = None  # 由于复用了msprobe中的BasePrecisionCompare，需要补上row_gpu属性，无作用
        self.dtype = dtype
        self.compare_column = compare_column
