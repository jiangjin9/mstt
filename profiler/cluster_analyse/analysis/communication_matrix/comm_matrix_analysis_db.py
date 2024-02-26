# Copyright (c) 2023, Huawei Technologies Co., Ltd.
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

from analysis.base_json_analysis import BaseJsonAnalysis
from common_func.DBManager import CustomizedNamedtupleFactory, DBManager
from common_func.constant import Constant
from prof_bean.communication_matrix_bean import CommunicationMatrix


class CommMatrixAnalysisDB:
    COMMUNICATION_MATRIX_TABLE = "CommAnalyzerMatrix"
    STAT_LIST = ["middle", "top", "bottom", "total"]
    TOTAL = "total"

    def __init__(self, params: any):
        self.collection_path = params.get(Constant.COLLECTION_PATH)
        self.matrix_info = params.get(Constant.COMM_DATA_DICT, {}).get(Constant.MATRIX_OPS)
        self.collective_group_dict = params.get(Constant.COMM_DATA_DICT, {}).get(Constant.COLLECTIVE_GROUP)
        self.comm_matrix_struct = {}
        self.res_comm_matrix = []

    def run(self):
        self.set_rank_tuple()
        self.combine_total_matrix_info()
        self.dump_data()

    def dump_data(self):
        output_path = os.path.join(self.collection_path, Constant.CLUSTER_ANALYSIS_OUTPUT)
        result_db = os.path.join(output_path, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER)
        DBManager.create_tables(result_db, self.COMMUNICATION_MATRIX_TABLE)
        conn, cursor = DBManager.create_connect_db(result_db)
        res = []
        for data in self.res_comm_matrix:
            res.append([data.rank_set, data.step, data.hccl_op_name, data.group_name, data.src_rank, data.dst_rank,
                        data.transit_time, data.transit_size, data.bandwidth, data.transport_type])
        if res:
            sql = "insert into {} values ({value})".format(self.COMMUNICATION_MATRIX_TABLE,
                                                           value="?," * (len(res[0]) - 1) + "?")
            DBManager.executemany_sql(conn, sql, res)
        DBManager.destroy_db_connect(conn, cursor)

    def check_add_op(self: any, op_name: str):
        """
        兼容2个版本，判断是否需要将此算子信息相加
        """
        for stat_name in self.STAT_LIST:
            if stat_name in op_name:
                if stat_name != self.TOTAL:
                    return False
            return True

    def combine_total_matrix_info(self):
        for rank_tuple, group_dict in self.comm_matrix_struct.items():
            if rank_tuple != Constant.P2P:
                rank_tuple = "(" + ",".join(str(i) for i in rank_tuple) + ")"
            for step, step_dict in group_dict.items():
                self.merge_same_info(step_dict, rank_tuple)
                self.combine_total_info(step_dict)

    def combine_total_info(self, step_dict: dict):
        link_key_set = set()
        total_dict = {}
        for op_name, matrix_dict in step_dict.items():
            if self.check_add_op(op_name):
                self.res_comm_matrix.extend(*matrix_dict.values())
                link_key_set.add(*matrix_dict.keys())
        for link_key in link_key_set:
            total_matrix_info = CustomizedNamedtupleFactory.generate_named_tuple_from_dto(CommunicationMatrix)
            for op_name, matrix_dict in step_dict.items():
                total_matrix_info = total_matrix_info.replace(transport_type=matrix_dict[link_key].transport_type,
                                                              op_name=matrix_dict[link_key].op_name,
                                                              hccl_op_name=Constant.TOTAL_OP_INFO,
                                                              rank_set=matrix_dict[link_key].rank_set,
                                                              step=matrix_dict[link_key].step,
                                                              src_rank=matrix_dict[link_key].src_rank,
                                                              dst_rank=matrix_dict[link_key].dst_rank,
                                                              transit_size=(total_matrix_info.transit_size + matrix_dict[link_key].transit_size),
                                                              transit_time=(total_matrix_info.transit_time + matrix_dict[link_key].transit_time))
            total_dict[link_key] = total_matrix_info
        for key, data in total_dict:
            bandwidth = BaseJsonAnalysis.compute_ratio(data.transit_size, data.transit_time)
            total_dict[key] = data.replace(bandwidth=bandwidth)
        self.res_comm_matrix.extend(total_dict.values())

    def combine_link_info(self, link_info, data):
        return link_info.replace(transport_type=data.transport_type,
                                 op_name=data.op_name,
                                 hccl_op_name=data.hccl_op_name,
                                 group_name=data.group_name,
                                 step=data.step,
                                 transit_size=(link_info.transit_size + data.transit_size),
                                 transit_time=(link_info.transit_time + data.transit_time))

    def merge_same_info(self, step_dict: dict, rank_tuple):
        def process_matrix():
            for data in op_list:
                if data.src_rank == data.dst_rank:
                    if data.src_rank not in local_global_rank_map:
                        local_global_rank_map[data.src_rank] = data.rank_id
                    elif local_global_rank_map[data.src_rank] != data.rank_id:
                        print(f"[WARNING] In the same communication group, local ranks projecting to global ranks "
                              f"repeat!")
                if matrix_info.src_rank == data.src_rank and matrix_info.dst_rank == data.dst_rank:
                    new_matrix_list[link_key] = self.combine_link_info(matrix_info, data)

        def convert_local_to_global_rank():
            res_dict = {}
            for key, new_matrix in new_matrix_list:
                src_rank = new_matrix.src_rank
                dst_rank = new_matrix.dst_rank
                src_rank = local_global_rank_map[src_rank] if src_rank in local_global_rank_map else src_rank
                dst_rank = local_global_rank_map[dst_rank] if dst_rank in local_global_rank_map else dst_rank
                bandwidth = BaseJsonAnalysis.compute_ratio(new_matrix.transit_size, new_matrix.transit_time)
                key = f"{src_rank}-{dst_rank}"
                res_dict[key] = new_matrix.replace(src_rank=src_rank, dst_rank=dst_rank, bandwidth=bandwidth)
            return res_dict

        local_global_rank_map = dict()
        for op_name, op_list in step_dict.items():
            new_matrix_list = {}
            link_key_set = set()
            for op_data in op_list:
                link_key_set.add(op_data.src_rank + "-" + op_data.dst_rank)
            for link_key in link_key_set:
                matrix_info = CustomizedNamedtupleFactory.generate_named_tuple_from_dto(CommunicationMatrix)
                matrix_info = matrix_info.replace(rank_set=rank_tuple,
                                                  src_rank=link_key.split('-')[0], dst_rank=link_key.split('-')[1])
                process_matrix()
            step_dict[op_name] = convert_local_to_global_rank()

    def set_rank_tuple(self):
        for data in self.matrix_info:
            op_name = data.hccl_op_name + "@" + data.group_name
            if data.type == Constant.P2P:
                rank_tuple = Constant.P2P
            else:
                rank_tuple = self.collective_group_dict.get(data.group_name)
            self.comm_matrix_struct.setdefault(rank_tuple, {}).setdefault(data.step, {}). \
                setdefault(op_name, []).append(data)
