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

from graph.graph import Graph
from graph.base_node import BaseNode
from graph.node_op import NodeOp
from tool.id_manager import IdManager
from tool.log import print_warn_log


class GraphParser(ABC):
    def __init__(self):
        self.graph = None

    @abstractmethod
    def parse(self, trace_out, model_class):
        raise NotImplementedError('Function parse need to be implemented.')

    def _update_stack(self, stack_info, is_forward=True):
        self.graph.depth = max(self.graph.depth, len(stack_info) + 1)
        self.graph.recent_node = None
        if not is_forward and not self.graph.root.pair:
            raw_id = self.graph.root.id + 'b'
            self._add_module(raw_id, self.graph.root.type, False)
        else:
            self.graph.recent_node = self.graph.root if is_forward else self.graph.root.pair
        for key, module_class in stack_info:
            if key in self.graph.rawid_map:
                node = self.graph.rawid_map.get(key)
                self.graph.recent_node = node
            else:
                self._add_module(key, module_class, is_forward)
    
    def _add_module(self, raw_id, module_class, is_forward=True):
        module_node = self._add_node(NodeOp.module, module_class, raw_id, is_forward)
        self.graph.recent_node = module_node
        return module_node
    
    def _add_node(self, node_op, node_type, raw_id, is_forward=True):
        this_node = BaseNode(node_op, node_type, self.graph.recent_node, is_forward)
        node_id = this_node.id
        self.graph.node_map[node_id] = this_node
        self.graph.rawid_map[raw_id] = this_node
        # 绑定反向关系
        if not is_forward:
            pair_id = IdManager.find_pair_id(node_id)
            if pair_id not in self.graph.node_map:
                print_warn_log(f'pair_id {pair_id} _add_node not found')
                return this_node
            f_node = self.graph.node_map.get(pair_id)
            BaseNode.add_direciton_pair(f_node, this_node)
        return this_node
    
    def _connect(self, input_id, output_id):
        if input_id not in self.graph.node_map or output_id not in self.graph.node_map:
            return
        inode = self.graph.node_map.get(input_id)
        onode = self.graph.node_map.get(output_id)
        istack = []
        while not self.graph._is_root(inode):
            istack.append(inode)
            inode = inode.upnode
        ostack = []
        while not self.graph._is_root(onode):
            ostack.append(onode)
            onode = onode.upnode
        while istack or ostack:
            if istack:
                inode = istack.pop()
            if ostack:
                onode = ostack.pop()
            if (inode.id == onode.id):
                continue
            BaseNode.add_data_flow(inode, onode)
