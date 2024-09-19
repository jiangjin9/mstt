# Copyright (c) 2024 Huawei Technologies Co., Ltd
# All rights reserved.
#
# Licensed under the BSD 3-Clause License  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://opensource.org/licenses/BSD-3-Clause
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import os
import logging

from prettytable import PrettyTable

from common.constant import Constant
from common.config import OpLevel,DataLevel,Config
from common.utils import get_current_time_str,create_csv_writer,setup_logging
from manager.group_manager import GroupManager
from prof_common.path_manager import PathManager

setup_logging()
class Analysis:
    
    @staticmethod
    def _add_data(tensor_data: list) -> list:
        '''
        tensor input data to dict
        '''
        keys=[
            Constant.RANK_ID, Constant.E2E_TIME, Constant.TOTAL_TIME, Constant.FREE_TIME,
            Constant.MAX_TIME, Constant.MIN_TIME, Constant.SIZE, Constant.BANDWIDTH, Constant.COUNT
            ]
        result=[]
        for op_index, tensor in enumerate(tensor_data):
            converted_dict = dict(zip(keys, tensor))
            op_type = OpLevel(op_index).name
            converted_dict[Constant.OP_TYPE] = op_type
            if op_type in (OpLevel.MUL.name, OpLevel.MATMUL.name,):
                converted_dict[Constant.BANDWIDTH] = Constant.NA
                converted_dict[Constant.BANDWIDTH_BENCHMARK] = Constant.NA
            else:
                bench_mark = Config.BANDWIDTH_BENCHMARK_TABLE.get(op_type).get(GroupManager().get_rank_size())
                converted_dict[Constant.BANDWIDTH_BENCHMARK] = "PASS" if converted_dict[Constant.BANDWIDTH] >= bench_mark else "FAIL"
            result.append(converted_dict)
        return result
    
    @staticmethod
    def _write_csv(csv_path: str, rank: int, complete_data: list):
        '''
        创建csv文件
        '''
        if not complete_data:
            logging.warning("No data to write")
            return
        headers = list(complete_data[0].keys()) if rank == 0 else []
        list_data = [list(data.values()) for data in complete_data]
        create_csv_writer(csv_path, headers, list_data)
        
    @staticmethod
    def _print_result(complete_data: list):
        table_data={}
        for card_data in complete_data:
            rank_id = card_data['RANK_ID']
            op_type = card_data['OP_TYPE']
            bandwidth_benchmark = card_data['BANDWIDTH_BENCHMARK']
            if rank_id not in table_data:
                table_data[rank_id] = {}
            table_data[rank_id][op_type]=bandwidth_benchmark
        all_op_types = [card_data['OP_TYPE'] for card_data in complete_data]
        table_rows=[
        [rank_id] + [table_data[rank_id].get(op_type, 'N/A') for op_type in all_op_types] for rank_id in sorted(table_data.keys())
        ]
        headers=['RANK_ID'] + all_op_types
        if rank_id == 0:
            table = PrettyTable(headers)
            table.add_rows(table_rows)
            table.border = False
            
    def analyze(self, rank: int, gather_list: list) -> bool:
        '''
        Analyze 主要对外入口
        '''
        if rank != 0:
            return True
        
        cur_dir = os.getcwd()
        if not PathManager.check_path_writeable(cur_dir):
            logging.error('The current path is not writable. Please ensure the write permission to write the result file.')
            return False
        output_dir = '%s/output' % cur_dir
        if  not os.path.exists(output_dir):
            os.mkdir(output_dir)

        csv_path=os.path.abspath("%s/analyze_%s.csv" % (output_dir, get_current_time_str()))

        for node, node_tensor in enumerate(gather_list):
            node_tensor_list = node_tensor.tolist()
            for rank_id, tensor_data in enumerate(node_tensor_list):
                complete_data = self._add_data(tensor_data)
                self._print_result(complete_data)
                self._write_csv(csv_path, node * GroupManager().get_rank_size() + rank_id, complete_data)
            logging.info('For further evaluation, please open csv file on %s', csv_path)
        return True