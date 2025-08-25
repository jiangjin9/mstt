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

from typing import Dict
import pandas as pd

from msprof_analyze.prof_common.logger import get_logger

logger = get_logger()


class StepTraceTimeBean:
    STEP = "Step"
    COMPLEMENT_HEADER = ["Step", "Type", "Index"]
    EXCLUDE_HEADER = ["Step", "Device_id"]

    def __init__(self, data: list):
        self._data = data

    @property
    def row(self) -> list:
        row = []
        for field_name in self._data.keys():
            if field_name in self.EXCLUDE_HEADER:
                continue
            try:
                row.append(float(self._data.get(field_name, )))
            except Exception as e:
                logger.warning(e)
                row.append(0)
        return row

    @property
    def step(self) -> str:
        return self._data.get(self.STEP, '')

    @property
    def all_headers(self) -> list:
        return self.COMPLEMENT_HEADER + list(self._data.keys())[1:]


class StepTraceTimeData:
    _MAPPING_DF = pd.DataFrame([
        ('Step', ['Step', 'step']),
        ('Comp', ['Computing', 'computing']),
        ('Comm_non_overlap', ['Communication(Not Overlapped)', 'communication_not_overlapped']),
        ('Overlap', ['Overlapped', 'overlapped']),
        ('Comm', ['Communication', 'communication']),
        ('Free', ['Free', 'free']),
        ('Stage', ['Stage', 'stage']),
        ('Bubble', ['Bubble', 'bubble']),
        ('Comm_non_overlap_excl_recv', [
            'Communication(Not Overlapped and Exclude Receive)',
            'communication_not_overlapped_and_exclude_receive'
        ]),
        ('Prep', ['Preparing', 'preparing']),
        ('Device_id', ['Device_id', 'deviceId'])
    ], columns=['short_name', 'possible_variations'])

    # Generate the mapping dictionary
    _COLUMN_MAPPING = {}
    for _, row in _MAPPING_DF.iterrows():
        for variation in row['possible_variations']:
            _COLUMN_MAPPING[variation] = row['short_name']

    def __init__(self):
        self.rank_data = {}
        self.mapping_record = {}  # key: rank_id, value: columns to standard_cols dict

    def add_rank_data(self, rank_id: int, raw_df: pd.DataFrame):
        if rank_id in self.rank_data:
            logger.warning(f"Duplicated rank_id: {rank_id}")
            return
        self._preprocess_data(rank_id, raw_df)

    def get_rank_data(self, rank_id: int):
        """
        Get processed data for specific rank
        """
        return self.rank_data.get(rank_id, None)

    def get_columns_mapping(self, rank_id=None):
        """
        Get columns mapping info for specific rank.
        If rank_id is None, check if all mappings are the same:
            - If all same, return the common mapping
            - If different, return None
        """
        if rank_id is not None:
            return self.mapping_record.get(rank_id, None)

        # When rank_id is None, check all mappings
        if not self.mapping_record:
            return None

        # Get all values
        values = list(self.mapping_record.values())
        first_value = values[0]

        # Check if all values are equal to the first value
        for value in values[1:]:
            if value != first_value:
                logger.warning(f"Step trace time columns are not same for cluster data")
                return None

        return first_value

    def get_cluster_data(self):
        """
        Get total data
        """
        return self._merge_data()

    def get_mapping_info(self, rank_id: int):
        """
        Get column mapping information for specific rank
        """
        return self.mapping_record.get(rank_id, None)

    def _merge_data(self):
        """
        Merge all rank DataFrames into a single combined DataFrame
        """
        if not self.rank_data:
            return pd.DataFrame()
        return pd.concat(list(self.rank_data.values()), ignore_index=True)

    def _preprocess_data(self, rank_id: int, df: pd.DataFrame):
        """
        1) Normalize the column names
        2) add rank_id if necessary
        """
        if df is None or df.empty:
            logger.warning(f"Invalid input for StepTraceTimeData, rank_id: {rank_id}")
            return
        new_df = df.copy()
        mapping_info = {}  # columns to standard mapping
        for column in new_df.columns:
            if column not in self._COLUMN_MAPPING:
                logger.warning(f"Unrecognized column in rank {rank_id} StepTraceTimeData: {column}")
                return
            mapping_info[column] = self._COLUMN_MAPPING[column]
        new_df.columns = mapping_info.values()

        if 'Device_id' not in new_df.columns:
            new_df['Device_id'] = rank_id
        self.rank_data[rank_id] = new_df
        self.mapping_record[rank_id] = mapping_info
