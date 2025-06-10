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
import pandas as pd
import shutil

from pathlib import Path
from msprof_analyze.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger
from msprof_analyze.prof_common.path_manager import PathManager
from msprof_analyze.prof_exports.moe2commop_export import Moe2CommopExport, MoeMaxCommOpIdExport, MoeMaxStringIdsExport

logger = get_logger()

class Moe2Commop(BaseRecipeAnalysis):

    #常量定义
    DEFAULT_RELAY = 0
    DEFAULT_RETRY = 0
    DEFAULT_DATA_TYPE = 0
    DEFAULT_ALG_TYPE = 0
    DEFAULT_COUNT = 0
    DEFAULT_OP_TYPE = 5

    def __init__(self, params):
        super().__init__(params)
        logger.info("Moe2Commop init.")
        self.communication_op = None

    @property
    def base_dir(self):
        return os.path.basename(os.path.dirname(__file__))

    def run(self, context):
        self.mapper_func(context)

    def _mapper_func(self, data_map, analysis_class):
        profiler_db_path = data_map.get(Constant.PROFILER_DB_PATH)
        rank_id = data_map.get(Constant.RANK_ID)

        # 将源目录的db拷贝至目标目录
        db_path_list = profiler_db_path.split(os.path.sep)
        sub_path = os.path.join(*db_path_list[-3:-2])
        db_path = Path(profiler_db_path)
        source_path = db_path.parent.parent
        output_path = os.path.join(self._output_path, sub_path)

        if not os.path.exists(source_path):
            logger.error(f"source path: {source_path} does not exist.")
            return None
        try:
            shutil.copytree(source_path, output_path)
        except Exception as e:
            logger.error(f"An error occurred while copying source db: {e}")
            return None

        # 获取db路径
        output_db_path = os.path.join(output_path, Constant.ASCEND_PROFILER_OUTPUT,
                                      f"ascend_pytorch_profiler_{rank_id}.db")

        # 获取最大StringId
        try:
            df_max_stringId = MoeMaxStringIdsExport(output_db_path, analysis_class).read_export_db()
            new_id = int(df_max_stringId['max_id'].iloc[0]) + 1 if not df_max_stringId.empty else 1
        except (KeyError, IndexError, ValueError) as e:
            logger.warning(f"Failed to get max string ID: {str(e)}")
            new_id = 1

        # 创建StringId的MOE_group记录
        new_row = pd.DataFrame({
            'id': [new_id],
            'value': ['MOE_group']
        })
        string_id_append = new_row[['id', 'value']]
        self.append_data(data=string_id_append, file_name=output_db_path,
                       table_name=Constant.TABLE_STRING_IDS, index=False, custom_db_path=output_db_path)

        # 读取主数据
        df = Moe2CommopExport(output_db_path, analysis_class).read_export_db()

        if df is None or df.empty:
            logger.warning(f"There is no stats data in {output_db_path}.")
            return None

        # 列检查
        required_columns = ['id', 'startNs', 'endNs', 'connectionId']
        if not all(col in df.columns for col in required_columns):
            logger.error(f"Missing required columns in DataFrame: {required_columns}")
            return None

        # 获取最大opId
        try:
            df_max_opId = MoeMaxCommOpIdExport(output_db_path, analysis_class).read_export_db()
            new_opId = int(df_max_opId['max_opId'].iloc[0]) + 1 if not df_max_opId.empty else 1
        except (KeyError, IndexError, ValueError) as e:
            logger.warning(f"Failed to get max communication op ID: {str(e)}")
            new_opId = 1

        # 构建结果DataFrame
        num_records = len(df)
        communication_op = pd.DataFrame({
            'opName': df['id'].astype(int),
            'startNs': df['startNs'].astype(int),
            'endNs': df['endNs'].astype(int),
            'connectionId': df['connectionId'].astype(int),
            'groupName': new_id,  # 用STRING_IDS表的字符串ID代替字符串
            'opId': range(new_opId, new_opId + num_records),
            'relay': self.DEFAULT_RELAY,
            'retry': self.DEFAULT_RETRY,
            'dataType': self.DEFAULT_DATA_TYPE,
            'algType': self.DEFAULT_ALG_TYPE,
            'count': self.DEFAULT_COUNT,
            'opType': self.DEFAULT_OP_TYPE
        }, dtype=int)

        # 排序和保存
        communication_op.sort_values('startNs', ascending=True, inplace=True)

        self.append_data(data=communication_op, file_name=output_db_path,
                       table_name=Constant.TABLE_COMMUNICATION_OP, index=False, custom_db_path=output_db_path)

        return data_map.get(Constant.RANK_ID)