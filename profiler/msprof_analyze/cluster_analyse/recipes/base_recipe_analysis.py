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
import argparse
import json
import os
import shutil
import sys
import traceback
from abc import abstractmethod, ABC

import pandas as pd

from msprof_analyze.prof_common.db_manager import DBManager
from msprof_analyze.cluster_analyse.common_func.utils import convert_unit
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.database_service import DatabaseService
from msprof_analyze.prof_common.logger import get_logger
from msprof_analyze.prof_common.path_manager import PathManager

logger = get_logger()


class BaseRecipeAnalysis(ABC):
    UNIT = "Us"
    DB_UNIT = "Ns"
    RANK_LIST = "rank_list"
    TP_SIZE = "tensor_model_parallel_size"
    PP_SIZE = "pipeline_model_parallel_size"
    DP_SIZE = "data_parallel_size"

    def __init__(self, params):
        self._collection_dir = params.get(Constant.COLLECTION_PATH, "")
        self._data_map = params.get(Constant.DATA_MAP, {})
        self._recipe_name = params.get(Constant.RECIPE_NAME, "")
        self._parallel_mode = params.get(Constant.PARALLEL_MODE, "")
        self._export_type = params.get(Constant.EXPORT_TYPE, "")
        self._cluster_analysis_output_path = os.path.join(
            params.get(Constant.CLUSTER_ANALYSIS_OUTPUT_PATH, self._collection_dir), Constant.CLUSTER_ANALYSIS_OUTPUT)
        self._output_path = self._cluster_analysis_output_path if self._export_type == "db" else os.path.join(
            self._cluster_analysis_output_path, self._recipe_name)
        rank_list = params.get(Constant.RANK_LIST, 'all')
        self._rank_list = rank_list if rank_list == "all" else [int(rank) for rank in rank_list.split(",") if
                                                                rank.isdigit()]
        self._extra_args = self.get_extra_argument(params.get(Constant.EXTRA_ARGS))
        PathManager.make_dir_safety(self._output_path)

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            logger.error(f"Failed to exit analysis: {exc_val}")
            traceback.print_exc(file=sys.stdout)

    @property
    def output_path(self):
        return self._output_path

    @property
    @abstractmethod
    def base_dir(self):
        """
        The directory name where stats.ipynb is located.
        return: os.path.basename(os.path.dirname(__file__))
        """
        raise NotImplementedError("Property base_dir need to be implemented.")

    @staticmethod
    def _filter_data(mapper_data):
        return [(rank, data) for rank, data in mapper_data if data is not None and len(data) != 0]

    @classmethod
    def add_parser_argument(cls, parser):
        pass

    @classmethod
    def get_extra_argument(cls, args_list) -> dict:
        parser = argparse.ArgumentParser()
        cls.add_parser_argument(parser)
        args, _ = parser.parse_known_args(args_list)
        return vars(args)

    @abstractmethod
    def run(self, context):
        raise NotImplementedError("Function run need to be implemented.")

    def mapper_func(self, context):
        return context.wait(
            context.map(
                self._mapper_func,
                self._get_rank_db(),
                analysis_class=self._recipe_name
            )
        )

    def dump_data(self, data, file_name, **kwargs):
        if kwargs.get('table_name'):
            self.dump_to_database(data, file_name, **kwargs)
        else:
            self.dump_to_csv(data, file_name, **kwargs)

    def dump_to_database(self, data, file_name, table_name, index=True, custom_db_path=None):
        result_db = custom_db_path if custom_db_path else os.path.join(self.output_path, file_name)
        conn, cursor = DBManager.create_connect_db(result_db)
        if isinstance(data, pd.DataFrame):
            data.to_sql(table_name, conn, if_exists='replace', index=index)
        else:
            logger.error(f"Unknown dump data type: {type(data)}")
        DBManager.destroy_db_connect(conn, cursor)

    def dump_to_csv(self, data, file_name, index=True, unit=None):
        result_csv = os.path.join(self.output_path, file_name)
        if isinstance(data, pd.DataFrame):
            data = convert_unit(data, self.DB_UNIT, unit or self.UNIT)
            data.to_csv(result_csv, index=index)
        else:
            logger.error(f"Unknown dump data type: {type(data)}")

    def create_notebook(self, filename, notebook_template_dir=None, replace_dict=None):
        if notebook_template_dir is None:
            template_path = os.path.dirname(__file__)
        else:
            template_path = notebook_template_dir
        output_file_path = os.path.join(self.output_path, filename)
        template_file = os.path.join(template_path, self.base_dir, filename)
        if replace_dict is None:
            shutil.copy(template_file, output_file_path)
        else:
            with open(template_file, 'r') as f:
                template_content = f.read()
                for key, value in replace_dict.items():
                    template_content = template_content.replace(str(key), str(value))
            with open(output_file_path, 'w') as f:
                f.write(template_content)
        logger.info(f"Notebook export path is: {output_file_path}")

    def add_helper_file(self, helper_file):
        helper_output_path = os.path.join(self.output_path, helper_file)
        helper_file_path = os.path.join(os.path.dirname(__file__), helper_file)

        if helper_file_path is not None:
            shutil.copy(helper_file_path, helper_output_path)

    def map_rank_pp_stage(self, distributed_args):
        tp_size = distributed_args.get(self.TP_SIZE, 1)
        pp_size = distributed_args.get(self.PP_SIZE, 1)
        dp_size = distributed_args.get(self.DP_SIZE, 1)
        rank_pp_stage_map = {}
        rank = 0
        for i in range(pp_size):
            for _ in range(tp_size * dp_size):
                rank_pp_stage_map[rank] = i
                rank += 1
        return rank_pp_stage_map

    def load_distributed_args(self):
        tp_size = self._extra_args.get("tp", None)
        pp_size = self._extra_args.get("pp", None)
        dp_size = self._extra_args.get("dp", None)
        if tp_size and pp_size and dp_size:
            if tp_size <= 0 or pp_size <= 0 or dp_size <= 0:
                logger.error("Invalid distributed_args, tp pp dp < 0.")
                return None
            return {
                self.TP_SIZE: tp_size,
                self.DP_SIZE: dp_size,
                self.PP_SIZE: pp_size,
            }
        else:
            rank_id = list(self._data_map.keys())[0]
            profiler_db_path = self._data_map[rank_id]
            db_path = os.path.join(profiler_db_path, Constant.SINGLE_OUTPUT, f"ascend_pytorch_profiler_{rank_id}.db")
            if os.path.exists(db_path):
                try:
                    service = DatabaseService(db_path)
                    service.add_table_for_query("META_DATA", ["name", "value"])
                    df = service.query_data().get("META_DATA", None)
                    distributed_args = df.loc[df["name"] == "distributed_args", "value"]
                    if distributed_args.empty:
                        distributed_args = {}
                        logger.error("Distributed args not in profiling files, please input manually.")
                    else:
                        distributed_args = json.loads(distributed_args.values[0])
                except Exception as err:
                    logger.error(err)
                    logger.error("Distributed args not in profiling files, please input manually.")
                    return None
                tp_size = distributed_args.get(self.TP_SIZE, 1)
                pp_size = distributed_args.get(self.PP_SIZE, 1)
                dp_size = distributed_args.get(self.DP_SIZE, 1)
                if not isinstance(tp_size, int) or not isinstance(pp_size, int) or not isinstance(dp_size, int):
                    logger.error("Invalid distributed_args in profiling files, please input manually.")
                    return None
                if tp_size <= 0 or pp_size <= 0 or dp_size <= 0:
                    logger.error("Invalid distributed_args in profiling files, please input manually.")
                    return None
                return {
                    self.TP_SIZE: tp_size,
                    self.PP_SIZE: pp_size,
                    self.DP_SIZE: dp_size,
                }
            logger.error(f"Db_file: {db_path} not exist.")
            return None

    def _get_rank_db(self):
        invalid_rank_id = []
        if self._rank_list == 'all':
            rank_ids = list(self._data_map.keys())
        else:
            rank_ids = []
            for rank_id in self._rank_list:
                if rank_id in self._data_map.keys():
                    rank_ids.append(rank_id)
                else:
                    invalid_rank_id.append(str(rank_id))
        db_paths = []
        for rank_id in rank_ids:
            rank_path = self._data_map[rank_id]
            profiler_db_path = os.path.join(rank_path, Constant.SINGLE_OUTPUT, f"ascend_pytorch_profiler_{rank_id}.db")
            analysis_db_path = os.path.join(rank_path, Constant.SINGLE_OUTPUT, f"analysis.db")
            if not os.path.exists(profiler_db_path):
                logger.warning(f"Profiler DB file not found, rank id: {rank_id}, db path: {profiler_db_path}")
                continue
            db_path_dict = {Constant.RANK_ID: rank_id, Constant.PROFILER_DB_PATH: profiler_db_path}
            if os.path.exists(analysis_db_path):
                db_path_dict[Constant.ANALYSIS_DB_PATH] = analysis_db_path
            else:
                logger.warning(f"Analysis DB file not found, rank id: {rank_id}, db path: {analysis_db_path}")
            db_paths.append(db_path_dict)
        if invalid_rank_id:
            logger.warning(f"Invalid Rank id : [{','.join(invalid_rank_id)}].")
        return db_paths

    def _get_profiler_db_path(self, rank_id, data_path):
        return os.path.join(data_path, Constant.SINGLE_OUTPUT, f"ascend_pytorch_profiler_{rank_id}.db")

    def _mapper_func(self, data_map, analysis_class):
        """
        Extract the profiling data required for cluster analysis from each device, and then aggregate the
        results from each device to be processed by a reduce function.
        Params:
            data_map: eg. {"RANK_ID": 1, "profiler_db_path": "xxxx/ascend_pytorch_profiler_1.db"}
            analysis_class: hccl_sum, compute_op_sum, cann_api_sum, mstx_sum……
        """
        pass