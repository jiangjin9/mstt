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

import os.path
import pandas as pd
from msprof_analyze.cluster_analyse.cluster_data_preprocess.mindspore_data_preprocessor import MindsporeDataPreprocessor
from msprof_analyze.cluster_analyse.cluster_data_preprocess.msprof_data_preprocessor import MsprofDataPreprocessor
from msprof_analyze.prof_common.database_service import DatabaseService
from msprof_analyze.cluster_analyse.prof_bean.step_trace_time_bean import StepTraceTimeData
from msprof_analyze.prof_common.path_manager import PathManager
from msprof_analyze.cluster_analyse.analysis.msprof_step_trace_time_adapter import (MsprofStepTraceTimeAdapter,
                                                                                    MsprofStepTraceTimeDBAdapter)
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger

logger = get_logger()


class StepTraceTimeParser:

    @staticmethod
    def check_file(file: str) -> bool:
        try:
            PathManager.check_file_size(file)
            PathManager.check_path_readable(file)
            return True
        except Exception as err:
            logger.warning(f"Check file failed: {file}, error message: {err}")
            return False

    @staticmethod
    def parse_from_step_trace_time_csv(profiling_dir_path: str) -> pd.DataFrame:
        """Parse step trace time data from CSV file for a single device"""
        step_time_file = os.path.join(profiling_dir_path, Constant.SINGLE_OUTPUT, Constant.STEP_TIME_CSV)
        if not StepTraceTimeParser.check_file(step_time_file):
            return pd.DataFrame()
        return pd.read_csv(step_time_file)

    @staticmethod
    def parse_from_analysis_db(profiling_dir_path: str) -> pd.DataFrame:
        """Parse step trace time data from analysis DB for a single device"""
        analysis_db = os.path.join(profiling_dir_path, Constant.SINGLE_OUTPUT, Constant.DB_COMMUNICATION_ANALYZER)
        data_service = DatabaseService(analysis_db, {})
        data_service.add_table_for_query(Constant.TABLE_STEP_TRACE)
        query_res = data_service.query_data()
        if Constant.TABLE_STEP_TRACE not in query_res:
            logger.warning(f"Failed to query {Constant.TABLE_STEP_TRACE} in {profiling_dir_path}")
            return pd.DataFrame()
        return pd.DataFrame(query_res.get(Constant.TABLE_STEP_TRACE))

    @staticmethod
    def parse_from_msprof_db(profiling_dir_path: str) -> pd.DataFrame:
        """Parse step trace time data from msprof DB for a single device"""
        profiler_db = MsprofDataPreprocessor.get_msprof_profiler_db_path(profiling_dir_path)
        step_time_dict = MsprofStepTraceTimeDBAdapter(
            {Constant.PROFILER_DB_PATH: profiler_db}).generate_step_trace_time_data()
        return pd.DataFrame(step_time_dict)

    @staticmethod
    def parse_from_mindspore_db(profiling_dir_path: str) -> pd.DataFrame:
        """Parse step trace time data from mindspore DB for a single device"""
        profiler_db = MindsporeDataPreprocessor.get_mindspore_db(profiling_dir_path)
        step_time_dict = MsprofStepTraceTimeDBAdapter(
            {Constant.PROFILER_DB_PATH: profiler_db}).generate_step_trace_time_data()
        return pd.DataFrame(step_time_dict)

    @staticmethod
    def parse_from_msprof_json(profiling_dir_path: str) -> pd.DataFrame:
        """Parse step trace time data from msprof JSON for a single device"""
        msprof_json = MsprofStepTraceTimeAdapter.find_msprof_json(os.path.join(profiling_dir_path,
                                                                               "mindstudio_profiler_output"))
        step_time_dict = MsprofStepTraceTimeAdapter(msprof_json).generate_step_trace_time_data()
        return pd.DataFrame(step_time_dict)

    @staticmethod
    def process_cluster_data(data_map: dict, parse_func: callable):
        """Process step trace time data for all devices in the cluster
        
        Args:
            data_map: Dictionary mapping rank_id to profiling directory path
            parse_func: Static parse function to use for each device
        """
        step_trace_data = StepTraceTimeData()
        for rank_id, profiling_dir_path in data_map.items():
            try:
                df = parse_func(profiling_dir_path)
                if not df.empty:
                    step_trace_data.add_rank_data(rank_id, df)
                else:
                    logger.warning(f"No valid step trace time data found for rank {rank_id}")
            except Exception as e:
                logger.error(f"Error processing data for rank {rank_id}: {str(e)}")
                continue

        return step_trace_data

