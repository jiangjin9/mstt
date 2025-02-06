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
import sqlite3
from pathlib import Path
import shutil
from common_func.utils import describe_duration
from common_func.db_manager import DBManager
from profiler.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from profiler.prof_common.constant import Constant
from profiler.prof_common.logger import get_logger
from profiler.prof_common.path_manager import PathManager
from profiler.prof_exports.filter_db_export import OPFilter
from profiler.prof_exports.filter_db_export import TaskFilter
from profiler.prof_exports.filter_db_export import CANNFilter
from profiler.prof_exports.filter_db_export import PYTORCHFilter

logger = get_logger()

FILTER_COMPUTE = "COMPUTE_TASK_INFO"
FILTER_TASK = "TASK"
FILTER_CANN = "CANN_API"
FILTER_PYTORCH = "PYTORCH_API"


class DatabaseFilter(BaseRecipeAnalysis):
    def __init__(self, params):
        super().__init__(params)
        logger.info("filter_db init.")

    @property
    def base_dir(self):
        return os.path.basename(os.path.dirname(__file__))

    def run(self, context):
        mapper_res = self.mapper_func(context)
        logger.info("Filtering database completed.")

    def _mapper_func(self, data_map, analysis_class):
        profiler_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)

        paths = profiler_db_path.split(os.path.sep)
        sub_path = os.path.join(*paths[-3:-1])

        output_path = os.path.join(self._output_path, "filter_db", sub_path)
        PathManager.make_dir_safety(output_path)

        filtered_db = os.path.join(output_path, f"ascend_pytorch_profiler_{rank_id}.db")
        shutil.copyfile(profiler_db_path, filtered_db)

        conn, cursor = DBManager.create_connect_db(filtered_db)

        op = OPFilter(filtered_db, analysis_class).read_export_db()
        op.to_sql(FILTER_COMPUTE, conn, if_exists="replace", index=False)
        task = TaskFilter(filtered_db, analysis_class).read_export_db()
        task.to_sql(FILTER_TASK, conn, if_exists="replace", index=False)
        cann = CANNFilter(filtered_db, analysis_class).read_export_db()
        cann.to_sql(FILTER_CANN, conn, if_exists="replace", index=False)
        pytorch = PYTORCHFilter(filtered_db, analysis_class).read_export_db()
        pytorch.to_sql(FILTER_PYTORCH, conn, if_exists="replace", index=False)

        DBManager.execute_sql(conn, "DROP TABLE IF EXISTS COMMUNICATION_TASK_INFO;")
        DBManager.execute_sql(conn, "DROP TABLE IF EXISTS TASK_PMU_INFO;")

        cursor.execute("VACUUM;")
        conn.commit()

        DBManager.destroy_db_connect(conn, cursor)
