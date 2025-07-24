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
from typing import List, Dict

import pandas as pd
import xlsxwriter

from msprof_analyze.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from msprof_analyze.prof_exports.mstx_event_export import MstxHostExport
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger
from msprof_analyze.prof_common.file_manager import FileManager
from msprof_analyze.cluster_analyse.recipes.cluster_display import display_rl_timeline_chart

logger = get_logger()


class RlAnalysis(BaseRecipeAnalysis):
    """Reinforcement Learning Profiling Data Analysis Recipe"""

    def __init__(self, params):
        super().__init__(params)
        self.events_summary = None

    @property
    def base_dir(self):
        return os.path.basename(os.path.dirname(__file__))

    def run(self, context):
        """Main entry point for the recipe"""
        mapper_res = self.mapper_func(context)
        self.reducer_func(mapper_res)
        self.generate_rl_event_statistic()
        self.generate_rl_event_summary()
        self.generate_timeline_thumbnail()
        if self._export_type == "db":
            self.save_db()
        elif self._export_type == "notebook":
            self.save_notebook()
        else:
            logger.error("Unknown export type.")

    def parse_rl_mstx_event(self, profiler_db_path: str, rank_id: int, roll: str) -> List[Dict]:
        """Parse MSTX events from database and extract non-default domain events"""
        events = []
        mstx_export = MstxHostExport(profiler_db_path, self._recipe_name, {})
        df = mstx_export.read_export_db()

        if df is None or df.empty:
            logger.warning(f"Rank {rank_id}: No MSTX events found in database")
            return events

        filtered_df = df[(df['domain'].notna())]
        if filtered_df.empty:
            logger.warning(f"Rank {rank_id}: No non-default domain events found")
            return events

        for _, row in filtered_df.iterrows():
            start_time_ms = row['cann_start_ts'] / (Constant.US_TO_MS * Constant.NS_TO_US)  # ns to ms
            end_time_ms = row['cann_end_ts'] / (Constant.US_TO_MS * Constant.NS_TO_US)  # ns to ms
            duration_ms = end_time_ms - start_time_ms
            event_data = {
                'name': row['msg'],
                "roll": roll,
                'domain': row['domain'],
                'start_time_ms': start_time_ms,
                'end_time_ms': end_time_ms,
                'duration_ms': duration_ms,
                'host_uid': row['host_uid'],
                'device_id': row['device_id'],
                'rank_id': rank_id,
                'tid': row['tid']
            }
            events.append(event_data)

        return events

    def reducer_func(self, mapper_res):
        """Process data collected from all ranks"""
        # Filter out None results
        reduce_results = [result for result in mapper_res if result is not None]

        if not reduce_results:
            logger.warning("No valid data collected from any rank")
            return

        self.events_summary = []
        for events in reduce_results:
            self.events_summary.extend(events)

        roll_start_times = {}
        for event in self.events_summary:
            roll = event['roll']
            start_time = event['start_time_ms']

            if roll not in roll_start_times:
                roll_start_times[roll] = start_time
            else:
                roll_start_times[roll] = min(roll_start_times[roll], start_time)

        sorted_rolls = sorted(roll_start_times.items(), key=lambda x: x[1])
        roll_sort_id = {roll: idx for idx, (roll, _) in enumerate(sorted_rolls)}

        for event in self.events_summary:
            event['roll_sort_id'] = roll_sort_id[event['roll']]

        self.events_summary = pd.DataFrame(self.events_summary)

    def generate_rl_event_statistic(self):
        """Generate both event summary and statistic data outputs"""
        # Group by roll, rank_id, and domain to calculate statistics
        statistic_data = []
        for (roll, rank_id, domain), group in self.events_summary.groupby(['roll', 'rank_id', 'domain']):
            duration_stats = group['duration_ms'].agg(['count', 'sum', 'max', 'min', 'mean'])

            statistic_data.append({
                'Roll': roll,
                'Rank ID': rank_id,
                'Domain': domain,
                'Count': int(duration_stats['count']),
                'Total Time (ms)': round(duration_stats['sum'], 3),
                'Max Time (ms)': round(duration_stats['max'], 3),
                'Min Time (ms)': round(duration_stats['min'], 3),
                'Mean Time (ms)': round(duration_stats['mean'], 3)
            })

        statistic_df = pd.DataFrame(statistic_data)
        statistic_df = statistic_df.sort_values(['Roll', 'Rank ID'])

        FileManager.create_xlsx_by_dataframe(
            df=statistic_df,
            excel_path=os.path.join(self._output_path, "rl_event_statistic.xlsx"),
            sheet_name="Rl Event Statistic",
            merge_columns=['Roll', 'Rank ID'],
            column_widths=[30, 20, 50, 20, 20, 20, 20, 20]
        )

    def generate_rl_event_summary(self):
        self.dump_data(self.events_summary, "rl_event_summary.csv", index=False)

    def generate_timeline_thumbnail(self):
        output_path = os.path.join(self.output_path, "rl_timeline_thumbnail.png")
        display_rl_timeline_chart(
            events_df=self.events_summary,
            output_path=output_path,
        )

    def save_notebook(self):
        """Save results in notebook format"""
        self.create_notebook("stats.ipynb")
        self.add_helper_file("cluster_display.py")

    def save_db(self):
        """Save to database format"""
        # Define table names
        TABLE_RL_EVENTS = "RlEvents"
        self.dump_data(self.events_summary, Constant.DB_RL_ANALYZER, TABLE_RL_EVENTS, index=False)

    def _mapper_func(self, data_map, analysis_class):
        """Collect RL performance data from a single rank"""
        profiler_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)
        roll = data_map.get(Constant.ROLL)

        if not profiler_db_path:
            logger.warning(f"Rank {rank_id}: profiler_db_path not found")
            return None

        events = self.parse_rl_mstx_event(profiler_db_path, rank_id, roll)

        return events

    def mapper_func(self, context):
        return context.wait(
            context.map(
                self._mapper_func,
                self._get_rank_db_with_roll(),
                analysis_class=self._recipe_name
            )
        )

    def _get_rank_db_with_roll(self):
        if self._rank_list != 'all':
            logger.warning("RL analysis currently only supports processing all ranks")
        rank_ids_with_roll = list(self._data_map.keys())
        db_paths = []
        for roll, rank_id in rank_ids_with_roll:
            rank_path = self._data_map[(roll, rank_id)]
            db_path_dict = {Constant.RANK_ID: rank_id, Constant.ROLL: roll, Constant.PROFILER_DB_PATH: ""}
            profiler_db_path = self._get_profiler_db_path(rank_id, rank_path)
            if os.path.exists(profiler_db_path):
                db_path_dict[Constant.PROFILER_DB_PATH] = profiler_db_path
            else:
                logger.warning(f"Profiler DB file not found, rank id: {rank_id}, db path: {profiler_db_path}.")

            if db_path_dict.get(Constant.PROFILER_DB_PATH):
                db_paths.append(db_path_dict)
        return db_paths
