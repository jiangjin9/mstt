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

import re
import json


class BaseNode:
    def __init__(self, node_op, node_type, up_node=None, is_forward=True):
        self.op = node_op
        self.type = node_type
        self.id = node_type
        self.data = {}
        self.outputs = []
        self.inputs = []
        self.output_data = {}
        self.input_data = {}
        self.upnode = up_node
        self.subnodes = []
        if up_node:
            up_node.add_subnode(self)
        self.is_forward = is_forward
        self.pair = None
        self.matched_node_link = []
        self.data_info = ''
        self.suggestions = {}

    def __str__(self):
        info = f'id:\t{self.id}'
        return info

    def get_info(self):
        info = f'{self.id}\t{self.op}'
        if not self.is_forward:
            info += '(b)'
        for key in self.data:
            info += f'\n{key}:\t{self.data.get(key)}'
        return info

    def add_subnode(self, node):
        if node.id == self.id:
            return
        self.subnodes.append(node)

    def get_yaml_dict(self):
        result = {}
        result['id'] = self.id
        result['node_type'] = self.op.value
        result['type'] = self.type
        result['data'] = json.dumps(self.data)
        result['output_data'] = self._del_item(self.output_data)
        result['input_data'] = self._del_item(self.input_data)
        result['outputs'] = [(edge_id, node.id) for edge_id, node in self.outputs]
        result['inputs'] = [(edge_id, node.id) for edge_id, node in self.inputs]
        result['upnode'] = self.upnode.id if self.upnode else 'None'
        result['subnodes'] = [node.id for node in self.subnodes]
        result['is_forward'] = self.is_forward
        result['pair'] = self.pair.id if self.pair else 'None'
        result['matched_node_link'] = self.matched_node_link
        result['suggestions'] = json.dumps(self.suggestions)
        return result

    @staticmethod
    def _del_item(data_dict):
        del_list = ['requires_grad', 'data_name', 'full_op_name']
        for key, value in data_dict.items():
            if not isinstance(value, dict):
                continue
            for item in del_list:
                if item in value:
                    del value[item]
            BaseNode._formate_floats(value)
            # 匹配冒号后面跟着的，由负数符号、字母和空格组成的字符串，直到遇到逗号或闭合大括号为止，例如将"A": a替换成"A": "a"
            data_dict[key] = re.sub(r'(?<=: )([-a-zA-Z\s]+)(?=[,}])', r'"\1"', json.dumps(value))

        return data_dict

    @staticmethod
    def _formate_floats(data_dict):
        for key, value in data_dict.items():
            if isinstance(value, float):
                data_dict[key] = round(value, 6)
