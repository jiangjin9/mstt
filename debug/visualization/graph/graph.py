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

import torch

from graph.base_node import BaseNode
from tool.dynamo_parser import DynamoParser
from tool.log import print_error_log


class Graph:
    def __init__(self):
        self.root = None
        self.recent_node = None
        self.depth = 0
        self.node_map = {}
        self.rawid_map = {}
    
    def build_graph(self, net:torch.nn.Module, x:torch.Tensor):
        self.root = BaseNode(net.__class__.__name__)
        self.recent_node = self.root

        raw_graph = DynamoParser.get_fx_graph_by_export(net, x)
        for raw_node in raw_graph.nodes:
            self._update_stack(raw_node)
            self._add_node(raw_node)
        for raw_node in raw_graph.nodes:
            node_id = DynamoParser.get_id(raw_node)
            for arg in raw_node.args:
                if isinstance(arg, tuple):
                    arg = arg[0]
                arg_id = DynamoParser.get_id(arg)
                if arg_id not in self.node_map:
                    continue
                self._connect(arg_id, node_id)
    
    def update_info(self, info_map):
        for key in info_map:
            if key not in self.node_map:
                print_error_log(f'{key} not found in node map')
                continue
            node = self.node_map.get(key)
            for sub_key in info_map.get(key):
                node.data[sub_key] = info_map.get(key).get(sub_key)
    
    def _connect(self, input_id, output_id):
        if input_id not in self.node_map or output_id not in self.node_map:
            return
        inode = self.node_map.get(input_id)
        onode = self.node_map.get(output_id)
        istack = []
        while not self._is_root(inode):
            istack.append(inode)
            inode = inode.upnode
        ostack = []
        while not self._is_root(onode):
            ostack.append(onode)
            onode = onode.upnode
        while istack or ostack:
            if istack:
                inode = istack.pop()
            if ostack:
                onode = ostack.pop()
            if (inode.id == onode.id):
                continue
            inode.add_output(onode)
            onode.add_input(inode)
    
    def _update_stack(self, raw_node):
        stack_info = DynamoParser.get_stack_info(raw_node)
        self.depth = max(self.depth, len(stack_info) + 1)
        self.recent_node = self.root
        for key in stack_info:
            if key in self.rawid_map:
                node = self.rawid_map.get(key)
                self.recent_node = node
            else:
                _, module_class = stack_info.get(key)
                self._add_module(key, module_class)

    def _add_node(self, raw_node):
        this_node = BaseNode(raw_node, self.recent_node)
        self.node_map[this_node.id] = this_node
        self.recent_node.add_subnode(this_node)
    
    def _add_module(self, raw_id, module_class):
        type_name = module_class.__name__
        module_node = BaseNode(type_name, self.recent_node)
        self.node_map[module_node.id] = module_node
        self.rawid_map[raw_id] = module_node
        self.recent_node.add_subnode(module_node)
        self.recent_node = module_node
    
    def _is_root(self, node):
        return node.id == self.root.id
    
    def __str__(self):
        infos = [f'{str(self.node_map.get(node_id))}' for node_id in self.node_map]
        info = "\n".join(infos)
        return info
