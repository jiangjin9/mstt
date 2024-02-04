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

from abc import ABC, abstractmethod

from ptdbg_ascend import PrecisionDebugger

from data.data_parser import DataParser
from tool.file_check_util import FileOpen
from tool.log import print_error_log, print_warn_log


class PtdbgParser(DataParser):
    def __init__(self):
        self.ptdbg_map = {}

    def parse(self, file_path, graph):
        self.ptdbg_map.clear()
        with FileOpen(file_path, 'r') as f:
            for line in f:
                data_list = PtdbgCell.parse(line)
                PtdbgCell.add_one_parse(self.ptdbg_map, data_list)
        # 搜索一下输入输出的匹配
        self._scan_edge(graph)
        self._clear_raw_data()
        return self.ptdbg_map

    def run(self, net, x, dump_path):
        debugger = PrecisionDebugger(dump_path=dump_path, hook_name="dump")
        debugger.configure_hook(summary_only=True)
        debugger.start()
        net(x)
        debugger.stop()
        debugger.step()
    
    def _scan_edge(self, graph):
        # 遍历已经存在于ptdbg_map的所有的节点
        for onode_id in self.ptdbg_map:
            if onode_id not in graph.node_map:
                print_warn_log('node id from ptdbg_map not found in graph nodemap')
                continue
            used_index = set()
            # 找到这个节点在图中的所有输入，尝试进行一一匹配
            for edge, target_node in graph.node_map.get(onode_id).inputs:
                inode_id = target_node.id
                match_result = self._match(inode_id, onode_id, used_index)
                if match_result:
                    self._add_edge(onode_id, edge, match_result)
    
    def _match(self, inode_id, onode_id, used_index):
        inputs = self.ptdbg_map.get(onode_id, {}).get('input', [])
        outputs = self.ptdbg_map.get(inode_id, {}).get('output', [])
        for index, value in enumerate(inputs):
            if index in used_index:
                continue
            if inode_id not in self.ptdbg_map:
                used_index.add(index)
                return value
            for output_data in outputs:
                if PtdbgCell._equal(value, output_data):
                    used_index.add(index)
                    return value
        return None
    
    def _add_edge(self, onode_id, edge_id, match_result):
        input_edge_str = 'input_edge'
        if input_edge_str not in self.ptdbg_map.get(onode_id):
            self.ptdbg_map.get(onode_id)[input_edge_str] = {}
        edge_dict = self.ptdbg_map.get(onode_id).get(input_edge_str)
        edge_dict[edge_id] = {
            "dtype": match_result[0],
            "shape": match_result[1],
            "max": match_result[2],
            "min": match_result[3],
            "average": match_result[4]
        }
    
    def _clear_raw_data(self):
        for key in self.ptdbg_map:
            if 'input' in self.ptdbg_map[key]:
                del self.ptdbg_map[key]['input']
            if 'output' in self.ptdbg_map[key]:
                del self.ptdbg_map[key]['output']


class PtdbgCell:
    # 解析输入的每一行数据，
    @staticmethod
    def parse(data):
        data = eval(data)
        name = PtdbgCell._process_name(data[0])
        if not name:
            return []
        key1 = name[3]
        key2 = name[4]
        dtype = data[3].split('.')[1]
        shape = data[4]
        max_value = data[5][0]
        min_value = data[5][1]
        mean_value = data[5][2]
        api_name = PtdbgCell._name_map(name[1], name[2])
        return [api_name, key1, key2, dtype, shape, max_value, min_value, mean_value]
    
    # 维护字典
    @staticmethod
    def add_one_parse(full_data, data):
        if not data:
            return
        api_name = data[0]
        if api_name not in full_data:
            full_data[api_name] = {}
        #data[2] 对应的input.0 或者input
        inoutput = data[2].split('.')
        key_name = f'{inoutput[0]}'
        if key_name not in full_data[api_name]:
            full_data[api_name][key_name] = []
        full_data[api_name][key_name].append(data[3:])

    @staticmethod
    def _process_name(data):
        # 输入Functional_relu_0_forward_output
        # 输出['Functional', 'relu', '0', 'forward', 'output']
        if "stack_info" in data:
            return []
        words = [word for word in data.split('_') if len(word) != 0]
        name = "_".join(words[1:-3]) # 合并Function/Tensor以后，编号以前的所有名字，因为可能会有下划线
        return [words[0]] + [name] + words[-3:]
    
    @classmethod
    def _name_map(cls, api_name, api_cnt):
        # 这里会删除apiname的下划线，从而匹配的更多
        api_name.replace('_', '')
        return f'{api_name}_{api_cnt}'
    
    @staticmethod
    def _equal(data1, data2):
        if len(data1) != 5 or len(data1) != len(data2):
            print_error_log('len data != 5')
            return False
        return data1 == data2

