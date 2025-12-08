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
from typing import List, Dict, Optional

import pandas as pd

from msprof_analyze.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from msprof_analyze.prof_exports.mstx_event_export import MstxHostExport
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger
from msprof_analyze.prof_common.file_manager import FileManager
from msprof_analyze.cluster_analyse.common_func.excel_utils import ExcelUtils
from msprof_analyze.cluster_analyse.recipes.cluster_display import RLAnalysisChart
from msprof_analyze.cluster_analyse.recipes.rl_analysis.rl_generate_html import generate_rl_timeline

logger = get_logger()


class RlAnalysis(BaseRecipeAnalysis):
    """Reinforcement Learning Profiling Data Analysis Recipe"""
    # RL Constant
    ROLL = "roll"

    # db table name
    TABLE_RL_EVENTS = "RlEvents"

    # communication rank domian name
    COMMUNICATION_GROUP_DOMAIN = 'communication_group'
 
    # File names
    EVENT_STATISTIC_FILE = "rl_event_statistic.xlsx"
    EVENT_SUMMARY_FILE = "rl_event_summary.csv"
    TIMELINE_THUMBNAIL_FILE = "rl_timeline_thumbnail.png"
    TIMELINE_THUMBNAIL_FILE_HTML = "rl_timeline.html"

    # Excel configuration
    EXCEL_SHEET_NAME = "Rl Event Statistic"
    EXCEL_MERGE_COLUMNS = ['Roll', 'Rank ID']
    EXCEL_COLUMN_WIDTHS = {'Roll': 30, 'Rank ID': 20, 'Domain': 50, 'Count': 20,
                           'Total Time (ms)': 20, 'Max Time (ms)': 20, 'Min Time (ms)': 20,
                           'Mean Time (ms)': 20}

    def __init__(self, params):
        super().__init__(params)
        self.events_summary: Optional[pd.DataFrame] = None

    @property
    def base_dir(self) -> str:
        return os.path.basename(os.path.dirname(__file__))

    def run(self, context):
        """Main entry point for the recipe"""
        mapper_res = self.mapper_func(context)
        self.reducer_func(mapper_res)
        self.generate_rl_event_statistic()
        self.generate_rl_event_summary()
        self.generate_timeline_thumbnail()
        self.generate_timeline_html()
        if self._export_type == Constant.DB:
            self.save_db()
        elif self._export_type == Constant.NOTEBOOK:
            self.save_notebook()
        else:
            logger.error(f"Unknown export type: {self._export_type}")

    def parse_rl_mstx_event(self, profiler_db_path: str, rank_id: int, roll: str) -> List[Dict]:
        """Parse MSTX events from database and extract non-default domain events"""
        events = []
        mstx_export = MstxHostExport(profiler_db_path, self._recipe_name)
        df = mstx_export.read_export_db()

        if df is None or df.empty:
            logger.warning(f"Rank {rank_id}: No MSTX events found in database")
            return events

        filtered_df = df[(df['domain'].notna())]
        if filtered_df.empty:
            logger.warning(f"Rank {rank_id}: No non-default domain events found")
            return events
        # Convert nanoseconds to milliseconds
        ns_to_ms = Constant.NS_TO_US * Constant.US_TO_MS
        filtered_df['start_time_ms'] = filtered_df['cann_start_ts'] / ns_to_ms
        filtered_df['end_time_ms'] = filtered_df['cann_end_ts'] / ns_to_ms
        filtered_df['duration_ms'] = filtered_df['end_time_ms'] - filtered_df['start_time_ms']

        for row in filtered_df.itertuples():
            event_data = {
                'name': row.msg,
                "roll": roll,
                'domain': row.domain,
                'start_time_ms': row.start_time_ms,
                'end_time_ms': row.end_time_ms,
                'duration_ms': row.duration_ms,
                'host_uid': row.host_uid,
                'device_id': row.device_id,
                'rank_id': rank_id,
                'tid': row.tid
            }
            events.append(event_data)

        return events

    def reducer_func(self, mapper_res):
        """Process data collected from all ranks"""
        # Remove None results
        reduce_results = [result for result in mapper_res if result is not None]

        if not reduce_results:
            logger.warning("No valid data collected from any rank")
            return

        self.events_summary = [
            event
            for events in reduce_results
            for event in events
        ]

        roll_rank_to_comm_groups = {}
        for event in self.events_summary:
            if event['domain'] == self.COMMUNICATION_GROUP_DOMAIN:
                roll_rank_to_comm_groups.setdefault((event['roll'], event['rank_id']), set()).add(event["name"])

        for event in self.events_summary:
            groups_set = roll_rank_to_comm_groups.get((event['roll'], event['rank_id']), set())
            event["communication_group"] = ",".join(groups_set) if groups_set else ""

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

        excel_utils = ExcelUtils()
        excel_utils.create_excel_writer(self._output_path, self.EVENT_STATISTIC_FILE, statistic_df)
        excel_utils.merge_duplicate_cells(self.EXCEL_MERGE_COLUMNS)
        excel_utils.set_column_width(self.EXCEL_COLUMN_WIDTHS)
        excel_utils.save_and_close()
        excel_utils.clear()

    def generate_rl_event_summary(self):
        self.dump_data(self.events_summary, self.EVENT_SUMMARY_FILE, index=False)

    def generate_timeline_thumbnail(self):
        output_path = os.path.join(self.output_path, self.TIMELINE_THUMBNAIL_FILE)
        RLAnalysisChart(self.events_summary).plot_timeline_thumbnail(output_path=output_path)

    def generate_timeline_html(self):
        input_csv = os.path.join(self.output_path, self.EVENT_SUMMARY_FILE)
        generate_rl_timeline(
            input_csv=input_csv, output_dir=self.output_path, output_filename=self.TIMELINE_THUMBNAIL_FILE_HTML
        )

    def save_notebook(self):
        """Save results in notebook format"""
        self.create_notebook("stats.ipynb")
        self.add_helper_file("cluster_display.py")

    def save_db(self):
        """Save to database format"""
        if self.events_summary is not None:
            self.dump_data(
                self.events_summary, 
                Constant.DB_CLUSTER_COMMUNICATION_ANALYZER, 
                self.TABLE_RL_EVENTS,
                index=False
            )

    def mapper_func(self, context):
        return context.wait(
            context.map(
                self._mapper_func,
                self._get_rank_db_with_roll(),
                analysis_class=self._recipe_name
            )
        )

    def _mapper_func(self, data_map, analysis_class):
        """Collect RL performance data from a single rank"""
        profiler_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)
        roll = data_map.get(RlAnalysis.ROLL)

        if not profiler_db_path:
            logger.warning(f"Rank {rank_id}: profiler_db_path not found")
            return None

        return self.parse_rl_mstx_event(profiler_db_path, rank_id, roll)

    def _get_rank_db_with_roll(self):
        """Get database path information for all ranks"""
        if self._rank_list != 'all':
            logger.error("RL analysis currently only supports processing all ranks")
            return []
        rank_ids_with_roll = list(self._data_map.keys())
        db_paths = []
        for roll, rank_id in rank_ids_with_roll:
            rank_path = self._data_map[(roll, rank_id)]
            db_path_dict = {Constant.RANK_ID: rank_id, RlAnalysis.ROLL: roll, Constant.PROFILER_DB_PATH: ""}
            profiler_db_path = self._get_profiler_db_path(rank_id, rank_path)
            if os.path.exists(profiler_db_path):
                db_path_dict[Constant.PROFILER_DB_PATH] = profiler_db_path
                db_paths.append(db_path_dict)
            else:
                logger.warning(f"Profiler DB file not found, rank id: {rank_id}, db path: {profiler_db_path}.")

        return db_paths
