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

from common_func.utils import describe_duration

from profiler.cluster_analyse.recipes.base_recipe_analysis import BaseRecipeAnalysis
from profiler.prof_common.constant import Constant
from profiler.prof_common.logger import get_logger
from profiler.prof_db_exports.hccl_sum_export import HcclSumExport

logger = get_logger()


def DoubleHash(data):
    UINT32_BITS = 32
    UINT32_MASK = 0xffffffff
    prime = [29, 131]
    hash_num = [0, 0]

    for d in data:
        hash_num[0] = (((hash_num[0] * prime[0]) & UINT32_MASK) + ord(d)) & UINT32_MASK
        hash_num[1] = (((hash_num[1] * prime[1]) & UINT32_MASK) + ord(d)) & UINT32_MASK

    return str((hash_num[0] << UINT32_BITS) | hash_num[1])


class HcclSum(BaseRecipeAnalysis):
    TABLE_ALL_RANK_STATS = "HcclAllRankStats"
    TABLE_PER_RANK_STATS = "HcclPerRankStats"
    TABLE_TOP_OP_STATS = "HcclTopOpStats"
    TABLE_GROUP_NAME_MAP = "HcclGroupNameMap"

    TOP_NUM = "top_num"
    DEFAULT_TOP_NUM = 15

    def __init__(self, params):
        super().__init__(params)
        logger.info("HcclSum init.")
        self.per_rank_stats = None
        self.all_rank_stats = None
        self.group_name_map = None
        self.top_op_stats = None
        self.top_num = params.get(self.TOP_NUM, self.DEFAULT_TOP_NUM)

    @property
    def base_dir(self):
        return os.path.basename(os.path.dirname(__file__))

    @staticmethod
    def _mapper_func(data_map, analysis_class):
        df = HcclSumExport(data_map[1], analysis_class).read_export_db()

        if df is None or df.empty:
            logger.warning(f"There is no stats data in {data_map[1]}.")
            return None

        df["Rank"] = data_map[0]
        return df

    @classmethod
    def add_parser_argument(cls, parser):
        BaseRecipeAnalysis.add_parser_argument(parser)
        parser.add_argument("--top_num", type=int, help="Duration cost top count", default=cls.DEFAULT_TOP_NUM)

    @classmethod
    def parse_argument(cls, args_parsed) -> dict:
        argument_dict = BaseRecipeAnalysis.parse_argument(args_parsed)
        argument_dict.update({
            cls.TOP_NUM: args_parsed.top_num
        })
        return argument_dict

    @classmethod
    def get_extra_argument(cls, params) -> dict:
        argument_dict = BaseRecipeAnalysis.get_extra_argument(params)
        argument_dict.update({
            cls.TOP_NUM: params.get(cls.TOP_NUM, cls.DEFAULT_TOP_NUM)
        })
        return argument_dict

    def mapper_func(self, context):
        return context.wait(
            context.map(
                self._mapper_func,
                self._get_rank_db(),
                analysis_class=self._recipe_name
            )
        )

    def reducer_func(self, mapper_res):
        mapper_res = list(filter(lambda df: df is not None, mapper_res))
        if not mapper_res:
            logger.error("Mapper data is None.")
            return
        self.per_rank_stats = pd.concat(
            describe_duration(df.groupby("OpType")["Duration"]).assign(Rank=df["Rank"][0]) for df in mapper_res)
        self.per_rank_stats.sort_values(by=["Rank"], inplace=True)
        all_op_data = pd.concat(mapper_res)
        self.all_rank_stats = describe_duration(all_op_data.groupby("OpType")["Duration"])
        grouped_op_stats = all_op_data.groupby("OpName")
        self.top_op_stats = describe_duration(grouped_op_stats["Duration"]).nlargest(self.top_num, "MeanNs")
        min_rank = []
        max_rank = []
        for op_name in self.top_op_stats.index:
            df = grouped_op_stats.get_group(op_name)
            min_rank.append(df[df["Duration"] == df["Duration"].min()]["Rank"].values[0])
            max_rank.append(df[df["Duration"] == df["Duration"].max()]["Rank"].values[0])
        self.top_op_stats["MinRank"] = min_rank
        self.top_op_stats["MaxRank"] = max_rank

        grouped_group_name_stats = all_op_data.groupby("GroupName")
        group_name_rank_map = grouped_group_name_stats.apply(
            lambda x: ';'.join(map(str, x['Rank'].drop_duplicates().sort_index()))).sort_index()
        self.group_name_map = pd.DataFrame(
            data={
                "GroupId": [key[-3:] for key in map(DoubleHash, group_name_rank_map.keys())],
                "Ranks": group_name_rank_map.values
            },
            index=sorted(grouped_group_name_stats.groups.keys())
        )
        self.group_name_map.index.name = "GroupName"
        self.group_name_map.sort_values("GroupId", inplace=True)

    def run(self, context):
        super().run(context)
        if self.top_num <= 0:
            logger.warning(f"HcclSum: top_num is set to a invalid value, "
                           f"it will be reset to default value({self.DEFAULT_TOP_NUM}).")
            self.top_num = self.DEFAULT_TOP_NUM
        mapper_res = self.mapper_func(context)
        self.reducer_func(mapper_res)

        if self._export_type == "db":
            self.save_db()
        elif self._export_type == "notebook":
            self.save_notebook()
        else:
            logger.error("Unknown export type.")

    def save_notebook(self):
        self.dump_data(self.all_rank_stats, os.path.join(self._get_output_dir(), "all_stats.csv"))
        self.dump_data(self.per_rank_stats, os.path.join(self._get_output_dir(), "rank_stats.csv"))
        self.dump_data(self.top_op_stats, os.path.join(self._get_output_dir(), "top_op_stats.csv"))
        self.dump_data(self.group_name_map, os.path.join(self._get_output_dir(), "group_name_map.csv"))
        self.create_notebook("stats.ipynb")
        self.add_helper_file("cluster_display.py")

    def save_db(self):
        self.dump_data(self.all_rank_stats, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER, self.TABLE_ALL_RANK_STATS)
        self.dump_data(self.per_rank_stats, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER, self.TABLE_PER_RANK_STATS)
        self.dump_data(self.top_op_stats, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER, self.TABLE_TOP_OP_STATS)
        self.dump_data(self.group_name_map, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER, self.TABLE_GROUP_NAME_MAP)
