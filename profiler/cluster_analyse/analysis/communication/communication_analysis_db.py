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
from prof_bean.communication_bandwidth_info_bean import CommunicationBandwidthInfo
from prof_bean.communication_time_info_bean import CommunicationTimeInfo


class CommunicationAnalysisDB:
    COMMUNICATION_BANDWIDTH_TABLE = "CommAnalyzerBandwidth"
    COMMUNICATION_TIME_TABLE = "CommAnalyzerTime"
    TIME_EXTENSION = "time"
    RANK_BAND_TYPE = "{}-{}"

    def __init__(self, params: any):
        self.collection_path = params.get(Constant.COLLECTION_PATH)
        self.communication_time_info = params.get(Constant.COMM_DATA_DICT, {}).get(Constant.COMMUNICATION_TIME_INFO)
        self.communication_bandwidth_info = params.get(Constant.COMM_DATA_DICT, {}).get(
            Constant.COMMUNICATION_BANDWIDTH_INFO)
        self.collective_group_dict = params.get(Constant.COMM_DATA_DICT, {}).get(Constant.COLLECTIVE_GROUP)
        self.comm_time_struct = {}
        self.comm_bandwidth_struct = {}
        self.res_comm_time = []
        self.res_comm_bandwidth = []

    def run(self):
        self.split_and_add_rank_set()
        self.combine_total_info()
        self.dump_data()

    def dump_data(self):
        output_path = os.path.join(self.collection_path, Constant.CLUSTER_ANALYSIS_OUTPUT)
        result_db = os.path.join(output_path, Constant.DB_CLUSTER_COMMUNICATION_ANALYZER)
        DBManager.create_tables(result_db, self.COMMUNICATION_TIME_TABLE, self.COMMUNICATION_BANDWIDTH_TABLE)
        res_time, res_bandwidth = [], []
        conn, cursor = DBManager.create_connect_db(result_db)
        for data in self.res_comm_time:
            res_time.append([*data])
        for data in self.res_comm_bandwidth:
            res_bandwidth.append([*data])
        if res_time:
            sql = "insert into {} values ({value})".format(self.COMMUNICATION_TIME_TABLE,
                                                           value="?," * (len(res_time[0]) - 1) + "?")
            DBManager.executemany_sql(conn, sql, res_time)
        if res_bandwidth:
            sql = "insert into {} values ({value})".format(self.COMMUNICATION_BANDWIDTH_TABLE,
                                                           value="?," * (len(res_time[0]) - 1) + "?")
            DBManager.executemany_sql(conn, sql, res_time)
        DBManager.destroy_db_connect(conn, cursor)

    def split_and_add_rank_set(self):
        for data in self.communication_time_info:
            if data.type == Constant.P2P:
                rank_tuple = Constant.P2P
            else:
                rank_tuple = self.collective_group_dict.get(data.group_name)
            self.comm_time_struct.setdefault(rank_tuple, {}).setdefault(data.step, []).append(data)
        for data in self.communication_bandwidth_info:
            if data.type == Constant.P2P:
                rank_tuple = Constant.P2P
            else:
                rank_tuple = self.collective_group_dict.get(data.group_name)
            self.comm_bandwidth_struct.setdefault(rank_tuple, {}).setdefault(data.step, []).append(data)

    def combine_total_info(self):
        for rank_tuple, op_dict in self.comm_time_struct:
            if rank_tuple != Constant.P2P:
                for step, data_list in op_dict.items():
                    self.compute_rank_set_total_time_info(data_list, rank_tuple, step)
            else:
                rank_set = set()
                for step, data_list in op_dict.items():
                    rank_set.add(data.rank_id for data in data_list)
                for step, data_list in op_dict.items():
                    self.compute_rank_set_total_time_info(data_list, rank_set, step, True)
        for rank_tuple, op_dict in self.comm_bandwidth_struct:
            for step, data_list in op_dict.items():
                self.compute_rank_set_total_bandwidth_info(data_list, rank_tuple, step)

    def compute_rank_set_total_bandwidth_info(self, data_list, rank_tuple, step, is_p2p=False):
        if not data_list:
            return
        data_dict = {}
        total_list = []
        rank_tuple = "(" + ",".join(str(i) for i in rank_tuple) + ")"
        for data in data_list:
            data = data.replace(rank_set=rank_tuple)
            rank_band_type = self.RANK_BAND_TYPE.format(data.rank_id, data.band_type)
            data_dict.setdefault(rank_band_type, []).append(data)
        self.res_comm_bandwidth.extend(data_list)
        for rank_band_type, bandwidth_list in data_dict.items():
            package_set = set()
            for data in bandwidth_list:
                package_set.add(data.package_size)
            for package in package_set:
                transit_time, transit_size, count, total_duration = 0.0, 0.0, 0.0, 0.0
                total_comm_bandwidth_info = \
                    CustomizedNamedtupleFactory.generate_named_tuple_from_dto(CommunicationBandwidthInfo)
                if not is_p2p:
                    total_comm_bandwidth_info = total_comm_bandwidth_info.replace(rankset=rank_tuple)
                else:
                    total_comm_bandwidth_info = total_comm_bandwidth_info.replace(rankset=Constant.P2P)
                for data in bandwidth_list:
                    transit_time += data.transit_time
                    transit_size += data.transit_size
                    if data.package_size == package:
                        count += data.count
                        total_duration += data.total_duration
                total_comm_bandwidth_info = total_comm_bandwidth_info.replace(package_size=package,
                                                                              step=step,
                                                                              transit_time=transit_time,
                                                                              transit_size=transit_size,
                                                                              count=count,
                                                                              hccl_op_name=Constant.TOTAL_OP_INFO,
                                                                              total_duration=total_duration,
                                                                              band_type=bandwidth_list[0].band_type,
                                                                              rank_id=bandwidth_list[0].rank_id)
                bandwidth = BaseJsonAnalysis.compute_ratio(total_comm_bandwidth_info.transit_size,
                                                           total_comm_bandwidth_info.transit_time)
                total_comm_bandwidth_info = total_comm_bandwidth_info.replace(bandwidth=bandwidth)
                total_list.append(total_comm_bandwidth_info)
        self.res_comm_bandwidth.extend(total_list)

    def compute_rank_set_total_time_info(self, data_list: list, rank_tuple: any, step: str, is_p2p: bool = False):
        if not data_list:
            return
        total_list = []
        rank_set = "(" + ",".join(str(i) for i in rank_tuple) + ")"
        for rank_id in rank_tuple:
            total_comm_time_info = CustomizedNamedtupleFactory.generate_named_tuple_from_dto(CommunicationTimeInfo)
            if not is_p2p:
                total_comm_time_info = total_comm_time_info.replace(rank_set=rank_set)
            else:
                total_comm_time_info = total_comm_time_info.replace(rank_set=Constant.P2P)
            for data in data_list:
                if data.rank_id == rank_id:
                    data = data.replace(rank_set=rank_set)
                    for index, item in enumerate(data._fields):
                        if item.endwith(self.TIME_EXTENSION):
                            total_comm_time_info = (total_comm_time_info[:index] + (total_comm_time_info[index] +
                                                                                    data[index])
                                                    + total_comm_time_info[index:])
            synchronization_time_ratio = BaseJsonAnalysis.compute_ratio(total_comm_time_info.synchronization_time,
                                                                        total_comm_time_info.synchronization_time +
                                                                        total_comm_time_info.transit_time)
            wait_time_ratio = BaseJsonAnalysis.compute_ratio(total_comm_time_info.wait_time,
                                                             total_comm_time_info.wait_time +
                                                             total_comm_time_info.transit_time)
            total_comm_time_info = total_comm_time_info.replace(hccl_op_name=Constant.TOTAL_OP_INFO,
                                                                step=step,
                                                                rank_id=rank_id,
                                                                wait_time_ratio=wait_time_ratio,
                                                                synchronization_time_ratio=synchronization_time_ratio)
            total_list.append(total_comm_time_info)
        self.res_comm_time.extend(data_list)
        self.res_comm_time.extend(total_list)
