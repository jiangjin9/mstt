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

import os
import pandas as pd

from msprof_analyze.cluster_analyse.common_func.context import ConcurrentContext
from msprof_analyze.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger
from msprof_analyze.prof_exports.cluster_time_summary_export import CommunicationTimeExport
from msprof_analyze.prof_exports.cluster_time_summary_export import MemoryAndDispatchTimeExport
from msprof_analyze.prof_common.database_service import DatabaseService

logger = get_logger()


class OverlapInfo:
    def __init__(self, start, end, overlap_type):
        self.start = start
        self.end = end
        self.type = overlap_type


class ClusterTimeSummary(BaseRecipeAnalysis):
    COMPUTING_TYPE = 0
    COMMUNICATION_TYPE = 1
    MEMORY_TYPE = 4
    STEP_TRACE = "step_trace"
    COMMUNICATION = "communication"
    MEMORY_AND_DISPATCH = "memory_and_dispatch"

    def __init__(self, params):
        super().__init__(params)
        self.db_paths = self._get_rank_db()
        self.stats_data = None

    @property
    def base_dir(self):
        return os.path.basename(os.path.dirname(__file__))

    @staticmethod
    def aggregate_stats(context: ConcurrentContext):
        step_trace_df_list = [future.result() for future in context.future_dict[ClusterTimeSummary.STEP_TRACE]]
        communication_df_list = [
            future.result()
            for future in context.future_dict[ClusterTimeSummary.COMMUNICATION]
        ]
        memory_and_dispatch_df_list = [
            future.result()
            for future in context.future_dict[ClusterTimeSummary.MEMORY_AND_DISPATCH]
        ]
        step_trace_df = pd.concat(step_trace_df_list, ignore_index=True)
        communication_df = pd.concat(communication_df_list, ignore_index=True)
        memory_and_dispatch_df = pd.concat(memory_and_dispatch_df_list, ignore_index=True)
        communication_df["communicationTransmitStageTime"] = \
            communication_df.groupby(["groupName", "opName", "step"])["communication_time"].transform("min")
        communication_df["communicationWaitStageTime"] = \
            communication_df["communication_time"] - communication_df["communicationTransmitStageTime"]
        transmit_and_wait_df = communication_df.groupby(["rank", "step"])[
            ["communicationWaitStageTime", "communicationTransmitStageTime"]].sum().reset_index()
        all_dfs = [step_trace_df, transmit_and_wait_df, memory_and_dispatch_df]
        merged_df = all_dfs[0]
        for df in all_dfs[1:]:
            merged_df = pd.merge(merged_df, df, on=['rank', 'step'], how='outer')
        # 根据 step 和 rank 列对合并后的 DataFrame 进行排序
        merged_df = merged_df.sort_values(by=['rank', 'step'])
        merged_df["free"] = merged_df["free"] - merged_df["memoryNotOverlapComputationCommunication"]
        merged_df = merged_df.rename(columns={
            'computing': 'computation', 
            'overlapped': 'communicationOverlapComputation',
            'communication_not_overlapped': 'communicationNotOverlapComputation'})
        return merged_df.sort_values(by=['rank', 'step'])

    @classmethod
    def get_memory_not_overlap(cls, df: pd.DataFrame):
        memory_not_overlap_time = 0  # free的时间段里面memory的总时间（异步拷贝）
        cur_block = OverlapInfo(df.iloc[0]["start"], df.iloc[0]["start"], -1)
        for time_info in df.itertuples():
            if cur_block.type == cls.MEMORY_TYPE:
                tmp_start = cur_block.start
                tmp_end = cur_block.end if time_info.start > cur_block.end else time_info.start
                if tmp_start < tmp_end:
                    memory_not_overlap_time += tmp_end - tmp_start
            if time_info.start > cur_block.end:
                cur_block.end = time_info.end
                cur_block.type = time_info.type
                cur_block.start = time_info.start
            else:
                cur_block.type = time_info.type if time_info.end > cur_block.end else cur_block.type
                cur_block.start = cur_block.end if time_info.end > cur_block.end else time_info.end
                cur_block.end = time_info.end if time_info.end > cur_block.end else cur_block.end
        # 此处为了添加最后一块数据
        if cur_block.type == cls.MEMORY_TYPE:
            memory_not_overlap_time += cur_block.end - cur_block.start
        return memory_not_overlap_time / Constant.TIME_UNIT_SCALE

    @classmethod
    def calculate_dispatch_time(cls, df: pd.DataFrame) -> pd.DataFrame:
        filtered_df = df[df['type'].isin([cls.COMPUTING_TYPE, cls.COMMUNICATION_TYPE])]
        result = filtered_df.groupby(['step'])['dispatch'].mean().reset_index()
        result = result.rename(columns={'dispatch': 'taskLaunchDelayAvgTime'})
        return result

    @classmethod
    def calculate_memory_time(cls, df: pd.DataFrame) -> pd.DataFrame:
        filtered_df = df[df['type'].isin([cls.MEMORY_TYPE])].copy()
        filtered_df['memory'] = filtered_df['end'] - filtered_df['start']
        result = filtered_df.groupby(['step'])['memory'].sum().reset_index()
        result['memory'] = result['memory'] / Constant.TIME_UNIT_SCALE
        return result

    def calculate_step_trace_time(self, data_map, analysis_class):
        analysis_db_path = data_map.get(Constant.ANALYSIS_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)
        data_service = DatabaseService(analysis_db_path)
        data_service.add_table_for_query(Constant.TABLE_STEP_TRACE, ["step", "computing",
                                                                     "communication_not_overlapped", "overlapped",
                                                                     "communication", "free", ])
        df = data_service.query_data().get(Constant.TABLE_STEP_TRACE)
        if df is None or df.empty:
            logger.warning(f"There is no stats data in {analysis_db_path}.")
            return None
        df.insert(0, "rank", rank_id)
        df["step"] = df["step"].astype(int)
        return df

    def calculate_communication_time(self, data_map, analysis_class):
        analysis_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        df = CommunicationTimeExport(analysis_db_path, analysis_class).read_export_db()
        return df

    def calculate_memory_and_dispatch_time(self, data_map, analysis_class):
        """
        rank  step memory computing_dispatch  communication_dispatch
        0       1    120    150                 200
        0       2    130    150                 200
        """
        profiler_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)
        df = MemoryAndDispatchTimeExport(profiler_db_path, analysis_class).read_export_db()
        if df is None or df.empty:
            logger.warning(f"There is no stats data in {profiler_db_path}.")
            return None
        memory_df = ClusterTimeSummary.calculate_memory_time(df)
        memory_not_overlap_df = (df.groupby(["step"]).apply(ClusterTimeSummary.get_memory_not_overlap).
                     reset_index(name="memoryNotOverlapComputationCommunication"))
        dispatch_df = ClusterTimeSummary.calculate_dispatch_time(df)
        result_df = pd.merge(memory_df, memory_not_overlap_df, on='step', how='inner')
        result_df = pd.merge(result_df, dispatch_df, on='step', how='inner')
        result_df.insert(0, "rank", rank_id)
        return result_df

    def mapper_func(self, context: ConcurrentContext):
        for db_map in self.db_paths:
            context.submit(self.STEP_TRACE, self.calculate_step_trace_time, db_map, self._recipe_name)
            context.submit(self.COMMUNICATION, self.calculate_communication_time,
                           db_map, self._recipe_name)
            context.submit(self.MEMORY_AND_DISPATCH, self.calculate_memory_and_dispatch_time,
                           db_map, self._recipe_name)

    def run(self, context: ConcurrentContext):
        logger.info("ClusterTimeSummary init.")
        self.mapper_func(context)
        context.wait_all_futures()
        self.stats_data = self.aggregate_stats(context)
        if self._export_type == Constant.DB:
            self.save_db()
        else:
            logger.warning("cluster_time_summary only supports export db.")

    def save_db(self):
        self.dump_data(self.stats_data, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER,
                       Constant.TABLE_CLUSTER_TIME_SUMMARY, index=False)
