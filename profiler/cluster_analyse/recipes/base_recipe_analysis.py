import os
import shutil
import sys
import traceback

import pandas as pd

from profiler.cluster_analyse.common_func.db_manager import DBManager
from profiler.cluster_analyse.common_func.utils import convert_unit
from profiler.prof_common.constant import Constant
from profiler.prof_common.logger import get_logger

logger = get_logger()


class BaseRecipeAnalysis:
    UNIT = "Us"
    DB_UNIT = "Ns"

    RANK_LIST = "rank_list"

    def __init__(self, params):
        self._params = params
        self._collection_dir = params.get(Constant.COLLECTION_PATH, "")
        self._data_map = params.get(Constant.DATA_MAP, {})
        self._recipe_name = params.get(Constant.RECIPE_NAME, "")
        self._mode = params.get(Constant.PARALLEL_MODE, "")
        self._export_type = params.get(Constant.EXPORT_TYPE, "")
        self._output_dir = None
        self._rank_list = params.get(self.RANK_LIST, 'all')

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self._params is not None and exc_type is not None:
            logger.error(f"Failed to exit analysis: {exc_val}")
            traceback.print_exc(file=sys.stdout)

    @property
    def base_dir(self):
        return os.path.basename(os.path.dirname(__file__))

    @staticmethod
    def _filter_data(mapper_data):
        return [(rank, data) for rank, data in mapper_data if data is not None and len(data) != 0]

    @classmethod
    def add_parser_argument(cls, parser):
        parser.add_argument("--rank_list", type=str, help="Rank id list", default='all')

    @classmethod
    def parse_argument(cls, args_parsed) -> dict:
        if args_parsed.rank_list == 'all':
            return {
                cls.RANK_LIST: 'all'
            }
        else:
            rank_str_list = args_parsed.rank_list.split(",")
            rank_list = [int(rank) for rank in rank_str_list if rank.isdigit()]
            return {
                cls.RANK_LIST: rank_list
            }

    @classmethod
    def get_extra_argument(cls, params) -> dict:
        return {
            cls.RANK_LIST: params.get(cls.RANK_LIST, "all")
        }

    @classmethod
    def _create_output_dir_name(cls, name):
        i = 1
        while os.path.exists(f"{name}-{i}"):
            i += 1
        return f"{name}-{i}"

    def run(self, context):
        pass

    def get_mode(self):
        return self._mode

    def get_recipe_name(self):
        return self._recipe_name

    def dump_data(self, data, file_name, table_name=None, index=True):
        output_path = os.path.join(self._collection_dir, Constant.CLUSTER_ANALYSIS_OUTPUT)
        if table_name:
            result_db = os.path.join(output_path, file_name)
            conn, cursor = DBManager.create_connect_db(result_db)
            if isinstance(data, pd.DataFrame):
                data.to_sql(table_name, conn, if_exists='replace', index=True)
            else:
                logger.error(f"Unknown dump data type: {type(data)}")
            DBManager.destroy_db_connect(conn, cursor)
        else:
            result_csv = os.path.join(output_path, file_name)
            if isinstance(data, pd.DataFrame):
                data = convert_unit(data, self.DB_UNIT, self.UNIT)
                data.to_csv(result_csv, index=index)
            else:
                logger.error(f"Unknown dump data type: {type(data)}")

    def create_notebook(self, filename, notebook_template_dir=None, replace_dict=None):
        if notebook_template_dir is None:
            template_path = os.path.dirname(__file__)
        else:
            template_path = notebook_template_dir
        output_path = os.path.join(self._get_output_dir(), filename)
        template_file = os.path.join(template_path, self.base_dir, filename)
        if replace_dict is None:
            shutil.copy(template_file, output_path)
        else:
            with open(template_file, 'r') as f:
                template_content = f.read()
                for key, value in replace_dict.items():
                    template_content = template_content.replace(str(key), str(value))
            with open(output_path, 'w') as f:
                f.write(template_content)
        logger.info(f"Notebook export path is: {self._get_output_dir()}")

    def add_helper_file(self, helper_file):
        helper_output_path = os.path.join(self._get_output_dir(), helper_file)
        helper_file_path = os.path.join(os.path.dirname(__file__), helper_file)

        if helper_file_path is not None:
            shutil.copy(helper_file_path, helper_output_path)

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
            db_path = os.path.join(rank_path, Constant.SINGLE_OUTPUT, f"ascend_pytorch_profiler_{rank_id}.db")
            if os.path.exists(db_path):
                db_paths.append((rank_id, db_path))
            else:
                logger.warning(f"DB file not found, rank id: {rank_id}, db path: {db_path}.")
        if invalid_rank_id:
            logger.warning(f"Invalid Rank id : [{','.join(invalid_rank_id)}].")
        return db_paths

    def _create_unique_output_dir(self):
        output_dir = os.path.join(self._collection_dir, Constant.CLUSTER_ANALYSIS_OUTPUT, self._recipe_name)

        if os.path.exists(output_dir):
            return self._create_output_dir_name(output_dir)
        return output_dir

    def _get_output_dir(self):
        if self._output_dir is None:
            self._output_dir = self._create_unique_output_dir()
            os.makedirs(self._output_dir)
        return self._output_dir
