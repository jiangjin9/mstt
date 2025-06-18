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
import os
import re
import pandas as pd

from msprof_analyze.cluster_analyse.analysis.step_trace_time_parser import StepTraceTimeParser
from msprof_analyze.prof_common.db_manager import DBManager
from msprof_analyze.cluster_analyse.common_func.utils import increase_shared_value
from msprof_analyze.cluster_analyse.cluster_utils.parallel_strategy_calculator import ParallelStrategyCalculator
from msprof_analyze.cluster_analyse.prof_bean.step_trace_time_bean import StepTraceTimeData
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.file_manager import FileManager
from msprof_analyze.prof_common.logger import get_logger
from msprof_analyze.cluster_analyse.analysis.msprof_step_trace_time_adapter import MsprofStepTraceTimeAdapter
from msprof_analyze.cluster_analyse.cluster_data_preprocess.msprof_data_preprocessor import MsprofDataPreprocessor
from msprof_analyze.cluster_analyse.analysis.msprof_step_trace_time_adapter import MsprofStepTraceTimeDBAdapter
from msprof_analyze.cluster_analyse.analysis.stage_group_analysis import StageInfoAnalysis

logger = get_logger()


class StepTraceTimeAnalysis:
    CLUSTER_TRACE_TIME_CSV = "cluster_step_trace_time.csv"
    CLUSTER_TRACE_TIME_TABLE = "ClusterStepTraceTime"
    PROFILER_METADATA_JSON = "profiler_metadata.json"
    PARALLEL_HEADERS = ["DP Index", "PP Index", "TP Index"]
    CLUSTER_CSV_HEADERS = ["Step", "Type", "Index", "Computing", "Communication(Not Overlapped)", "Overlapped",
                           "Communication", "Free", "Stage", "Bubble",
                           "Communication(Not Overlapped and Exclude Receive)", "Preparing"]
    STANDARD_COLUMN_ORDER = ["Step", "Type", "Index", "Comp", "Comm_non_overlap", "Overlap", "Comm", "Free", "Stage",
                             "Bubble", "Comm_non_overlap_excl_recv", "Prep"]

    def __init__(self, param: dict):
        self.collection_path = param.get(Constant.COLLECTION_PATH)
        self.cluster_analysis_output_path = param.get(Constant.CLUSTER_ANALYSIS_OUTPUT_PATH)
        self.data_map = param.get(Constant.DATA_MAP)
        self.communication_data_dict = param.get(Constant.COMM_DATA_DICT, {})
        self.step_df = pd.DataFrame()
        self.header_to_column_mapping = {}
        self.data_type = param.get(Constant.DATA_TYPE)
        self.data_simplification = param.get(Constant.DATA_SIMPLIFICATION)
        self.distributed_args = None
        self.is_msprof = param.get(Constant.IS_MSPROF)
        self.is_mindspore = param.get(Constant.IS_MINDSPORE)

    @staticmethod
    def get_max_data_row(data_group_list: list):
        if not data_group_list:
            return []
        ret = []
        for item in zip(*data_group_list):
            ret.append(max(item))
        return ret

    def run(self, completed_processes, lock):
        self.load_distributed_args()
        self.load_step_trace_time_data()
        self.analyze_step_time()
        self.partition_ranks_data()
        self.dump_data()
        increase_shared_value(completed_processes, lock)
        logger.info("StepTraceTimeAnalysis completed")

    def partition_ranks_data(self):
        if not self.distributed_args:
            return

        if not isinstance(self.distributed_args, dict):
            self.distributed_args = None
            return

        try:
            calculator = ParallelStrategyCalculator(**self.distributed_args)
            parallelism_map = calculator.run()
        except Exception as err:
            logger.error(err)
            self.distributed_args = None
            return

        step_df_ranks = self.step_df[self.step_df['Type'] == Constant.RANK]['Index'].unique().tolist()
        if len(parallelism_map) > len(step_df_ranks):
            missing_rank_ids = [
                rank_id
                for rank_id in range(len(parallelism_map))
                if rank_id not in step_df_ranks
            ]
            logger.warning("Step trace data length should equal to real rank numbers, but get step data length ="
                           "%s, real rank numbers = %s, maybe lost some rank ids = %s, please check your profiling "
                           "data.", str(len(step_df_ranks)), str(len(parallelism_map)), str(missing_rank_ids))

        if len(parallelism_map) < len(step_df_ranks):
            logger.error("Step trace data length should equal to real rank numbers, but get step data length = %s,"
                         " real rank numbers = %s, maybe parallel params in profiler_metadata.json is error, "
                         "please check your metadata data.",
                         str(len(step_df_ranks)), str(len(parallelism_map)))
            self.distributed_args = None
            return

        # Add parallel strategy columns
        for header in self.PARALLEL_HEADERS:
            self.step_df[header] = 'NA'

        # Update parallel strategy values for rank type rows
        rank_mask = self.step_df['Type'] == Constant.RANK
        for idx in self.step_df[rank_mask].index:
            rank_id = self.step_df.loc[idx, 'Index']
            if isinstance(rank_id, int) and rank_id in parallelism_map:
                parallel_values = parallelism_map[rank_id]
                if parallel_values:
                    for header, value in zip(self.PARALLEL_HEADERS, parallel_values):
                        self.step_df.loc[idx, header] = value

    def dump_data(self):
        if self.step_df.empty:
            logger.warning("Can't get step time info!")
            return
        output_path = os.path.join(self.cluster_analysis_output_path, Constant.CLUSTER_ANALYSIS_OUTPUT)
        if self.data_type == Constant.TEXT:
            self._dump_text(output_path)
        else:
            self._dump_db(output_path)

    def load_step_trace_time_data(self):
        if self.data_type == Constant.TEXT:
            parser_method = StepTraceTimeParser.parse_from_msprof_db if self.is_msprof \
                else StepTraceTimeParser.parse_from_step_trace_time_csv
        else:  # DB case
            if self.is_msprof:
                parser_method = StepTraceTimeParser.parse_from_msprof_db
            else:
                parser_method = StepTraceTimeParser.parse_from_mindspore_db if self.is_mindspore \
                    else StepTraceTimeParser.parse_from_analysis_db

        step_trace_time = StepTraceTimeParser.process_cluster_data(self.data_map, parser_method)
        self.step_df = step_trace_time.get_cluster_data()
        self.step_df['Type'] = Constant.RANK
        self.step_df = self.step_df.rename(columns={'Device_id': 'Index'})
        self.header_to_column_mapping = step_trace_time.get_columns_mapping()

    def load_distributed_args(self):
        for _, profiling_dir_path in self.data_map.items():
            metadata_path = os.path.join(profiling_dir_path, self.PROFILER_METADATA_JSON)
            if os.path.exists(metadata_path):
                metadata = FileManager.read_json_file(metadata_path)
                self.distributed_args = metadata.get(Constant.DISTRIBUTED_ARGS, None) if metadata else None
            if self.distributed_args:
                return

    def analyze_step_time(self):
        # Process stage data
        stage_list = self.generate_stage_group_list()
        if not stage_list:
            return

        # Group data by step and stage
        stage_data = []
        # Handle both None and numeric steps
        for step in self.step_df['Step'].unique():
            if pd.isna(step):
                step_data = self.step_df[self.step_df['Step'].isna()]
            else:
                step_data = self.step_df[self.step_df['Step'] == step]
            for stage in stage_list:
                stage_ranks = set(stage)
                stage_rows = step_data[step_data['Index'].isin(stage_ranks)]
                if not stage_rows.empty:
                    # Calculate max values for numeric columns excluding Step, Index, and Type
                    exclude_cols = ['Step', 'Index', 'Type']
                    max_cols = [col for col in self.step_df.columns if col not in exclude_cols]
                    max_values = stage_rows[max_cols].max()
                    stage_row = {'Step': step, 'Type': Constant.STAGE, 'Index': tuple(stage)}
                    stage_row.update(max_values.to_dict())
                    stage_data.append(stage_row)

        # Add stage data to DataFrame
        if stage_data:
            stage_df = pd.DataFrame(stage_data)
            self.step_df = pd.concat([self.step_df, stage_df], ignore_index=True)

    def get_headers(self):
        if not self.step_df.empty:
            return list(self.step_df.columns)
        return []

    def generate_stage_group_list(self):
        if Constant.STAGE in self.communication_data_dict:
            return self.communication_data_dict[Constant.STAGE]
        params = {
            Constant.CLUSTER_ANALYSIS_OUTPUT_PATH: self.cluster_analysis_output_path,
            Constant.DATA_TYPE: self.data_type,
            Constant.DATA_SIMPLIFICATION: self.data_simplification,
            Constant.COMM_DATA_DICT: self.communication_data_dict
        }
        stage_analyzer = StageInfoAnalysis(params)
        stage_list = stage_analyzer.run()
        return stage_list

    def _dump_text(self, output_path):
        save_df = self.step_df.copy()
        existing_columns = [col for col in self.STANDARD_COLUMN_ORDER if col in save_df.columns]
        existing_columns.extend([col for col in self.PARALLEL_HEADERS if col in save_df.columns])
        save_df = save_df[existing_columns]  # Reorder columns
        try:
            if self.header_to_column_mapping:
                column_to_header = {v: k for k, v in self.header_to_column_mapping.items()}
                save_df = save_df.rename(columns=column_to_header)
            save_df.to_csv(os.path.join(output_path, self.CLUSTER_TRACE_TIME_CSV), index=False)
        except Exception as err:
            logger.error(f"Dump {self.CLUSTER_TRACE_TIME_CSV} failed, err: {err}")

    def _dump_db(self, output_path):
        save_df = self.step_df.copy()
        # Process stage type Index for DB data
        stage_mask = save_df['Type'] == Constant.STAGE
        if stage_mask.any():
            save_df.loc[stage_mask, 'Index'] = save_df.loc[stage_mask, 'Index'].apply(
                lambda x: "(" + ",".join(str(i) for i in x) + ")" if isinstance(x, tuple) else x
            )
        # Reorder columns
        existing_columns = [col for col in self.STANDARD_COLUMN_ORDER if col in save_df.columns]
        existing_columns.extend([col for col in self.PARALLEL_HEADERS if col in save_df.columns])
        save_df = save_df[existing_columns]

        # Add missing parallel headers with None values
        for col in self.PARALLEL_HEADERS:
            if col not in save_df:
                save_df[col] = None
        result_db = os.path.join(output_path, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER)
        try:
            DBManager.create_tables(result_db, self.CLUSTER_TRACE_TIME_TABLE)
            data = save_df.values.tolist()
            conn, cursor = DBManager.create_connect_db(result_db)
            sql = "insert into {} values ({value})".format(self.CLUSTER_TRACE_TIME_TABLE,
                                                           value="?," * (len(save_df.columns) - 1) + "?")
            DBManager.executemany_sql(conn, sql, data)
        except Exception as err:
            logger.error(f"Dump {self.CLUSTER_TRACE_TIME_TABLE} failed, err: {err}")
        finally:
            DBManager.destroy_db_connect(conn, cursor)
