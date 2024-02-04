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

import torch.fx as fx

from tool.id_manager import IdManager
from tool.log import print_error_log
from graph.edge_manager import EdgeManager


class BaseNode:
    def __init__(self, node_op, node_type, up_node=None, is_forward=True):
        self.op = node_op
        self.type = node_type
        self.id = IdManager.get_id(self.type, is_forward)
        self.data = {}
        self.outputs = []
        self.inputs = []
        self.upnode = up_node
        self.subnodes = []
        if up_node:
            up_node.add_subnode(self)
        self.is_forward = is_forward
        self.pair = None
    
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
    
    def update_edge(self, info):
        for edge_id in info:
            EdgeManager.set_edge(edge_id, info.get(edge_id))
    
    def get_yaml_dict(self):
        result = {}
        result['id'] = self.id
        result['node_type'] = self.op.value
        result['type'] = self.type
        result['data'] = self.data
        result['outputs'] = [(edge_id, node.id) for edge_id, node in self.outputs]
        result['inputs'] = [(edge_id, node.id) for edge_id, node in self.inputs]
        result['upnode'] = self.upnode.id if self.upnode else 'None'
        result['subnodes'] = [node.id for node in self.subnodes]
        result['is_forward'] = self.is_forward
        result['pair'] = self.pair.id if self.pair else 'None'
        return result

    @staticmethod
    def add_data_flow(inode, onode, edge_id=-1):
        if not inode or not onode:
            return -1
        if inode.id == onode.id:
            return -1
        if edge_id == -1:
            edge_id = EdgeManager.init_data_flow()
        inode.outputs.append((edge_id, onode))
        onode.inputs.append((edge_id, inode))
        return edge_id
    
    @staticmethod
    def add_direciton_pair(node1, node2):
        if not node1 or not node2:
            return
        if node1.type != node2.type or node1.is_forward == node2.is_forward:
            print_error_log("Error in add_direction_pair")
            return
        node1.pair = node2
        node2.pair = node1
