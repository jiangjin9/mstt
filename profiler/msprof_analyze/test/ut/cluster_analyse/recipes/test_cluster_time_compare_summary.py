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
from unittest import mock
import pandas as pd

from msprof_analyze.cluster_analyse.recipes.cluster_time_compare_summary.cluster_time_compare_summary import \
    ClusterTimeCompareSummary
from msprof_analyze.prof_common.constant import Constant

NAMESPACE = "msprof_analyze.prof_common"


class TestClusterTimeCompareSummary(unittest.TestCase):
    PARAMS = {
        Constant.COLLECTION_PATH: "/data",
        Constant.DATA_MAP: {},
        Constant.DATA_TYPE: Constant.DB,
        Constant.CLUSTER_ANALYSIS_OUTPUT_PATH: "./test_cluster_time_compare_summary",
        Constant.RECIPE_NAME: "ClusterTimeCompareSummary",
        Constant.RECIPE_CLASS: ClusterTimeCompareSummary,
        Constant.PARALLEL_MODE: Constant.CONCURRENT_MODE,
        Constant.EXPORT_TYPE: Constant.DB,
        ClusterTimeCompareSummary.RANK_LIST: Constant.ALL,
    }

    def test_check_params_is_valid_should_return_false_when_bp_param_does_not_exist(self):
        params = {}
        params.update(self.PARAMS)
        self.assertFalse(ClusterTimeCompareSummary(params).check_params_is_valid())

    def test_check_params_is_valid_should_return_false_when_export_type_is_notebook(self):
        params = {Constant.EXTRA_ARGS: ["--bp", "/data2"]}
        params.update(self.PARAMS)
        params[Constant.EXPORT_TYPE] = Constant.NOTEBOOK
        self.assertFalse(ClusterTimeCompareSummary(params).check_params_is_valid())

    def test_check_params_is_valid_should_return_false_when_base_path_is_invalid(self):
        params = {Constant.EXTRA_ARGS: ["--bp", "/data2"]}
        params.update(self.PARAMS)
        with mock.patch(NAMESPACE + ".path_manager.PathManager.check_input_file_path", side_effect=RuntimeError):
            self.assertFalse(ClusterTimeCompareSummary(params).check_params_is_valid())

    def test_check_params_is_valid_should_return_false_when_table_cluster_time_summary_does_not_exist(self):
        params = {}
        params.update(self.PARAMS)
        with mock.patch(NAMESPACE + ".db_manager.DBManager.check_tables_in_db", return_value=False):
            self.assertFalse(ClusterTimeCompareSummary(params).check_params_is_valid())

    def test_check_params_is_valid_should_return_false_when_base_table_cluster_time_summary_does_not_exist(self):
        params = {Constant.EXTRA_ARGS: ["--bp", "/data2"]}
        params.update(self.PARAMS)
        with mock.patch(NAMESPACE + ".path_manager.PathManager.check_input_file_path"), \
            mock.patch(NAMESPACE + ".db_manager.DBManager.check_tables_in_db", side_effect=[True, False]):
            self.assertFalse(ClusterTimeCompareSummary(params).check_params_is_valid())

    def test_run_when_all_parameters_are_normal(self):
        params = {Constant.EXTRA_ARGS: ["--bp", "/data2"]}
        params.update(self.PARAMS)
        params[Constant.EXPORT_TYPE] = ""
        base_cluster_time_summary_df_dict = {
            Constant.TABLE_CLUSTER_TIME_SUMMARY: pd.DataFrame(
                {
                    "rank": [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6],
                    "step": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
                    "computation": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "communicationNotOverlapComputation": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "communicationOverlapComputation": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "communication": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "free": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "communicationWaitStageTime": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "communicationTransmitStageTime": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "memory": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "memoryNotOverlapComputationCommunication": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13],
                    "taskLaunchDelayAvgTime": [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13]
                }
            )
        }
        cluster_time_summary_df_dict = {
            Constant.TABLE_CLUSTER_TIME_SUMMARY: pd.DataFrame(
                {
                    "rank": [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7],
                    "step": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
                    "computation": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "communicationNotOverlapComputation": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "communicationOverlapComputation": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "communication": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "free": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "communicationWaitStageTime": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "communicationTransmitStageTime": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "memory": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "memoryNotOverlapComputationCommunication": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16],
                    "taskLaunchDelayAvgTime": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16]
                }
            )
        }
        expected_result = pd.DataFrame({
            "rank": [0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6],
            "step": [0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1],
            "computationDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "communicationNotOverlapComputationDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
                                                       1.0, 1.0, 1.0, 1.0],
            "communicationOverlapComputationDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
                                                    1.0, 1.0, 1.0, 1.0],
            "communicationDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "freeDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "communicationWaitStageTimeDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "communicationTransmitStageTimeDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
                                                   1.0, 1.0, 1.0, 1.0],
            "memoryDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0],
            "memoryNotOverlapComputationCommunicationDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0,
                                                             1.0, 1.0, 1.0, 1.0],
            "taskLaunchDelayAvgTimeDiff": [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
        })
        with mock.patch(NAMESPACE + ".path_manager.PathManager.check_input_file_path"), \
            mock.patch(NAMESPACE + ".db_manager.DBManager.check_tables_in_db", side_effect=[True, True]), \
            mock.patch(NAMESPACE + ".database_service.DatabaseService.query_data",
                       side_effect=[cluster_time_summary_df_dict, base_cluster_time_summary_df_dict]):
            cluster_time_compare_summary = ClusterTimeCompareSummary(params)
            cluster_time_compare_summary.run()
            self.assertTrue(cluster_time_compare_summary.compare_result.equals(expected_result))

