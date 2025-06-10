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

import os

from acs_msprobe.dataset.msprobe_summary_dataset import SummaryDumpDataset, SummaryStackDataset
from acs_msprobe.tools import const as constant


class SummaryDumpDatasetFactory:

    @staticmethod
    def create_dataset(**kwargs):
        input_path = kwargs.get("input_path")
        if input_path is None or not os.path.exists(input_path):
            raise ValueError(f"Invalid input path: {input_path}")
        if SummaryDumpDatasetFactory._is_json_dataset(input_path):
            return SummaryDumpDataset(**kwargs), SummaryStackDataset(**kwargs)
        else:
            return TypeError(f"Unsupported summary dump dataset. Please check your input path: {input_path}")

    @staticmethod
    def _is_json_dataset(data_dir):
        for rank in os.listdir(data_dir):
            if constant.API_DUMP_JSON_FILE_NAME in os.listdir(os.path.join(data_dir, rank)):
                return True
        return False
