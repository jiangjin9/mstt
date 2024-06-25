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
import re
from ..graph_utils import GraphConst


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

    @staticmethod
    def _handle_item(data_dict):
        del_list = ['requires_grad', 'data_name', 'full_op_name']
        for key, value in data_dict.items():
            if not isinstance(value, dict):
                continue
            for item in del_list:
                if item in value:
                    del value[item]
            BaseNode._format_data(value)

        return data_dict

    @staticmethod
    def _format_data(data_dict):
        """
        格式化数据，小数保留6位，处理一些异常值
        """
        for key, value in data_dict.items():
            if isinstance(value, str):
                # 将单引号删掉，None换成null避免前端解析错误
                value = value.replace("'", "").replace('None', 'null')
                value = BaseNode._format_decimal_string(value)
            if value is None or value == ' ':
                value = 'null'
            if isinstance(value, float):
                value = round(value, GraphConst.DECIMAL)
            if not isinstance(value, (list, tuple, dict, str)):
                value = str(value)
            data_dict[key] = value

    @staticmethod
    def _format_decimal_string(s):
        """
        使用正则表达式匹配包含数字、小数点和可选的百分号的字符串
        """
        pattern = re.compile(r'\d+\.\d+%?')
        matches = pattern.findall(s)
        for match in matches:
            is_percent = match.endswith('%')
            number_str = match.rstrip('%')
            decimal_part = number_str.split('.')[1]
            # 如果小数位数大于6，进行处理
            if len(decimal_part) > GraphConst.DECIMAL:
                number_float = float(number_str)
                if is_percent:
                    number_float /= 100
                formatted_number = f"{number_float:.{GraphConst.DECIMAL}f}"
                # 如果原来是百分数，加回百分号
                if is_percent:
                    formatted_number += '%'
                # 替换原字符串中的数值部分
                s = s.replace(match, formatted_number)
        return s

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
        result['data'] = self.data
        result['output_data'] = self._handle_item(self.output_data)
        result['input_data'] = self._handle_item(self.input_data)
        result['outputs'] = [(edge_id, node.id) for edge_id, node in self.outputs]
        result['inputs'] = [(edge_id, node.id) for edge_id, node in self.inputs]
        result['upnode'] = self.upnode.id if self.upnode else 'None'
        result['subnodes'] = [node.id for node in self.subnodes]
        result['is_forward'] = self.is_forward
        result['pair'] = self.pair.id if self.pair else 'None'
        result['matched_node_link'] = self.matched_node_link
        result['suggestions'] = self.suggestions
        return result
