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
from common.constant import Constant
from common.config import OpLevel,DataLevel,Config
from common.utils import get_current_time_str,create_csv_writer
from manager.group_manager import GroupManager
from prettytable import PrettyTable
class Analyse:
    def analyse(self, rank: int, gather_list: list) -> bool:
        '''
        Analyse 主要对外入口
        '''
        if rank != 0:
            return True
        csv_path=os.path.abspath(os.path.join(f"./analyse_{get_current_time_str()}.csv"))
        for node_id,node_tensor in enumerate(gather_list):
            node_tensor_list = node_tensor.tolist()
            for rank_id,tensor_data in enumerate(node_tensor_list):
                complete_data = self._add_data(tensor_data)
                self._print_result(complete_data)
                self._write_csv(csv_path,node_id * GroupManager().get_rank_size() + rank_id, complete_data)
        print(f'For further evaluation, please open csv file on {csv_path}')
        return True
    def _add_data(self, tensor_data: list) -> list:
        '''
        tensor input data to dict
        '''
        keys=[
            Constant.RANK_ID, Constant.E2E_TIME, Constant.TOTAL_TIME, Constant.FREE_TIME,
            Constant.MAX_TIME, Constant. MIN_TIME,Constant. SIZE,Constant. BANDWIDTH, Constant.COUNT
            ]
        result=[]
        for index, tensor in enumerate(tensor_data):
            converted_dict = dict(zip(keys, tensor))
            op_type = OpLevel(index).name
            converted_dict[Constant.OP_TYPE] = op_type
            if op_type in (OpLevel.MUL.name, OpLevel.MATMUL.name,):
                converted_dict[Constant.BANDWIDTH] = Constant.NA
                converted_dict[Constant.BANDWIDTH_BENCHMARK] = Constant.NA
            else:
                bench_mark = Config.BANDWIDTH_BENCHMARK_TABLE.get(op_type).get(GroupManager().get_rank_size())
                converted_dict[Constant.BANDWIDTH_BENCHMARK] = "PASS" if converted_dict[Constant.BANDWIDTH] >= bench_mark else "FAIL"
            result.append(converted_dict)
        return result
    
    def _print_result(self, complete_data: list):
        table_data={}
        for card in complete_data:
            rank_id = card['RANK_ID']
            op_type = card['OP_TYPE']
            bandwidth_benchmark = card['BANDWIDTH_BENCHMARK']
            if rank_id not in table_data:
                table_data[rank_id] = {}
            table_data[rank_id][op_type]=bandwidth_benchmark
        all_op_types = [card['OP_TYPE'] for card in complete_data]
        table_rows=[
        [rank_id] + [table_data[rank_id].get(op_type, 'N/A') for op_type in all_op_types] for rank_id in sorted(table_data.keys())
        ]
        headers=['RANK_ID'] + all_op_types
        if rank_id == 0:
            table = PrettyTable(headers)
            table.add_rows(table_rows)
            table.border = False
            print(table)
        elif 1<= rank_id <= 9:
            print('  ',table_rows[0][0],'  ',table_rows[0][1],' ',table_rows[0][2],'     ',table_rows[0][3],'        ',table_rows[0][4],'        ',table_rows[0][5],'      ',table_rows[0][6])
        elif 10<= rank_id:
            print(' ',table_rows[0][0],'  ',table_rows[0][1],' ',table_rows[0][2],'     ',table_rows[0][3],'        ',table_rows[0][4],'        ',table_rows[0][5],'      ',table_rows[0][6])
        '''
        for data in complete_data:
            print(f"rank is {data.get(Constant.RANK_ID)}, op type is {data.get(Constant.OP_TYPE)},"
                  f"e2e_time is {data.get(Constant.E2E_TIME)}, total_time is {data.get(Constant.TOTAL_TIME)},"
                  f"free_time is {data.get(Constant.FREE_TIME)}, max_time is {data.get(Constant.MAX_TIME)},"
                  f"min_time is {data.get(Constant.MIN_TIME)}, size is {data.get(Constant.SIZE)} GB,"
                  f"bandwidth is {data.get(Constant.BANDWIDTH)} GB/s,"
                  f"bandwidth {data.get(Constant.BANDWIDTH_BENCHMARK)}"
                  )
        '''
    def _write_csv(self, csv_path: str, rank: int, complete_data: list):
        '''
        创建csv文件
        '''
        if not complete_data:
            print("ERROR no data.")
            return
        headers = list(complete_data[0].keys()) if rank == 0 else []
        list_data = [list(d.values()) for d in complete_data]
        create_csv_writer(csv_path, headers, list_data)