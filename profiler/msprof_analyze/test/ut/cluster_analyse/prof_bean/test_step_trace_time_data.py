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

import unittest
import pandas as pd
from msprof_analyze.cluster_analyse.prof_bean.step_trace_time_bean import StepTraceTimeData


class TestStepTraceTimeData(unittest.TestCase):
    def setUp(self):
        self.step_trace_data = StepTraceTimeData()
        # Sample data for testing
        self.sample_df = pd.DataFrame({
            'Step': ['Step1', 'Step2'],
            'Computing': [1.0, 2.0],
            'Communication': [0.5, 1.0],
            'Free': [0.2, 0.3]
        })

    def test_add_rank_data_when_valid_dataframe_then_success(self):
        # Test adding data from DataFrame
        self.step_trace_data.add_rank_data(0, self.sample_df)
        rank_data = self.step_trace_data.get_rank_data(0)

        self.assertIsNotNone(rank_data)
        self.assertEqual(len(rank_data), 2)
        self.assertEqual(list(rank_data.columns), ['Step', 'Comp', 'Comm', 'Free', 'Device_id'])
        self.assertEqual(rank_data['Device_id'].iloc[0], 0)

    def test_add_rank_data_when_duplicate_rank_id_then_keep_original(self):
        # Test handling of duplicate rank_id
        self.step_trace_data.add_rank_data(0, self.sample_df)
        self.step_trace_data.add_rank_data(0, self.sample_df)  # Should log warning
        rank_data = self.step_trace_data.get_rank_data(0)
        self.assertEqual(len(rank_data), 2)  # Should still have original data

    def test_get_cluster_data_when_multiple_ranks_then_merged_successfully(self):
        # Test merging data from multiple ranks
        self.step_trace_data.add_rank_data(0, self.sample_df)
        self.step_trace_data.add_rank_data(1, self.sample_df)

        cluster_data = self.step_trace_data.get_cluster_data()
        self.assertEqual(len(cluster_data), 4)  # 2 rows per rank
        self.assertEqual(len(cluster_data['Device_id'].unique()), 2)

    def test_get_mapping_info_when_valid_rank_then_return_mapping(self):
        # Test getting mapping information
        self.step_trace_data.add_rank_data(0, self.sample_df)
        mapping_info = self.step_trace_data.get_mapping_info(0)

        self.assertIsNotNone(mapping_info)
        self.assertEqual(mapping_info['Computing'], 'Comp')
        self.assertEqual(mapping_info['Communication'], 'Comm')
        self.assertEqual(mapping_info['Free'], 'Free')

    def test_add_rank_data_when_empty_dataframe_then_no_data_added(self):
        # Test handling of invalid input
        empty_df = pd.DataFrame()
        self.step_trace_data.add_rank_data(0, empty_df)
        self.assertIsNone(self.step_trace_data.get_rank_data(0))

    def test_add_rank_data_when_column_variations_then_normalized_successfully(self):
        # Test column name normalization with different variations
        df_with_variations = pd.DataFrame({
            'step': ['Step1', 'Step2'],
            'computing': [1.0, 2.0],
            'communication_not_overlapped': [0.5, 1.0],
            'overlapped': [0.3, 0.4]
        })

        self.step_trace_data.add_rank_data(0, df_with_variations)
        rank_data = self.step_trace_data.get_rank_data(0)

        self.assertIsNotNone(rank_data)
        self.assertIn('Step', rank_data.columns)
        self.assertIn('Comp', rank_data.columns)
        self.assertIn('Comm_non_overlap', rank_data.columns)
        self.assertIn('Overlap', rank_data.columns)

    def test_get_columns_mapping_when_specific_rank_then_return_mapping(self):
        # Test getting mapping for a specific rank
        self.step_trace_data.add_rank_data(0, self.sample_df)
        mapping = self.step_trace_data.get_columns_mapping(0)
        
        self.assertIsNotNone(mapping)
        self.assertEqual(mapping['Step'], 'Step')
        self.assertEqual(mapping['Computing'], 'Comp')
        self.assertEqual(mapping['Communication'], 'Comm')
        self.assertEqual(mapping['Free'], 'Free')

    def test_get_columns_mapping_when_all_ranks_same_then_return_common_mapping(self):
        # Test getting mapping when all ranks have same mapping
        self.step_trace_data.add_rank_data(0, self.sample_df)
        self.step_trace_data.add_rank_data(1, self.sample_df)
        
        mapping = self.step_trace_data.get_columns_mapping()
        self.assertIsNotNone(mapping)
        self.assertEqual(mapping['Step'], 'Step')
        self.assertEqual(mapping['Computing'], 'Comp')
        self.assertEqual(mapping['Communication'], 'Comm')
        self.assertEqual(mapping['Free'], 'Free')

    def test_get_columns_mapping_when_different_mappings_then_return_none(self):
        # Test getting mapping when ranks have different mappings
        df1 = pd.DataFrame({
            'Step': ['Step1'],
            'Computing': [1.0],
            'Communication': [0.5],
            'Free': [0.2]
        })
        df2 = pd.DataFrame({
            'step': ['Step1'],
            'computing': [1.0],
            'communication': [0.5],
            'free': [0.2]
        })
        
        self.step_trace_data.add_rank_data(0, df1)
        self.step_trace_data.add_rank_data(1, df2)
        
        mapping = self.step_trace_data.get_columns_mapping()
        self.assertIsNone(mapping)

    def test_get_columns_mapping_when_no_data_then_return_none(self):
        # Test getting mapping when no data exists
        mapping = self.step_trace_data.get_columns_mapping()
        self.assertIsNone(mapping)
