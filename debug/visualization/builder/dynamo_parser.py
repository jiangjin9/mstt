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
import torch.fx as fx
from torch.export import export

from builder.graph_parser import GraphParser
from graph.graph import Graph
from graph.base_node import BaseNode
from graph.node_op import NodeOp
from tool.log import print_warn_log, print_error_log
from tool.id_manager import IdManager


class DynamoParser(GraphParser):
    def __init__(self):
        super(DynamoParser, self).__init__()
    
    def parse(self, trace_out, model_class):
        f_graph = trace_out[0]
        self.graph = Graph()
        self._parse_once(trace_out, model_class, True)
        if not trace_out[1]:
            return self.graph
        self._parse_once(trace_out, model_class, False)
        return self.graph

    def _parse_once(self, trace_out, module_class, is_forward=True):
        if len(trace_out) != 2:
            print_error_log("len of trace_out != 2")
            return
        if is_forward:
            self.graph.root = self._add_module(module_class.__name__ + '_0', module_class.__name__)
        else:
            self.graph.recent_node = None
            raw_id = self.graph.root.id + 'b'
            self._add_module(raw_id, self.graph.root.type, False)  
        graph = trace_out[0 if is_forward else 1]
        self._generate_nodes(graph, is_forward)
        self._connect_graph(graph, is_forward)  

    def _generate_nodes(self, graph, is_forward):
        for raw_node in graph.nodes:
            if str(raw_node) in self.graph.rawid_map:
                continue
            stack_info = self.get_stack_info(raw_node, is_forward)
            self._update_stack(stack_info, is_forward)
            node_op = self.get_op(raw_node)
            node_type = self.get_type(raw_node)
            raw_id = str(raw_node)
            self._add_node(node_op, node_type, raw_id, is_forward)
    
    def _connect_graph(self, graph, is_forward):
        # 连线依赖fx_node.args数据，它记录了对应节点的所有输入节点
        # 基于args信息，通过稀疏的连接表对BaseNode及其相关父节点进行连接
        for raw_node in graph.nodes:
            raw_id = str(raw_node)
            if raw_id not in self.graph.rawid_map:
                continue
            this_node = self.graph.rawid_map.get(raw_id)
            if not is_forward and this_node.is_forward :
                continue
            node_id = this_node.id
            for arg in raw_node.args:
                self._add_raw_input(arg, node_id)

    def _add_raw_input(self, arg, node_id):
        if isinstance(arg, tuple):
            for one_arg in arg:
                self._add_raw_input(one_arg, node_id)
        else:
            arg_id = str(arg)
            if arg_id in self.graph.rawid_map:
                self._connect(self.graph.rawid_map.get(arg_id).id, node_id)

    def get_stack_info(self, node: fx.Node, is_forward=True):
        if is_forward:
            return self._get_forward_stack_info(node)
        else:
            return self._get_backward_stack_info(node)

    @staticmethod
    def get_type(fx_node: fx.Node):
        node_str = str(fx_node)
        if fx_node.op == "placeholder":
            return node_str
        elif fx_node.op == "call_function":
            splits = node_str.split('_')
            if len(splits) >= 2 and splits[-1].isdigit():
                result = "_".join(splits[:-1])
                return result
            else:
                return node_str
        elif fx_node.op == "output":
            return "output"
        else:
            print_error_log(f'unknown type for {str(fx_node)}')
            return "unknown"
    
    @staticmethod
    def get_op(fx_node: fx.Node):
        node_type = NodeOp.output
        if fx_node.op == "placeholder":
            node_type = NodeOp.tensor
        elif fx_node.op == "call_function":
            if 'source_fn' not in fx_node.meta:
                node_type = NodeOp.function_api
            elif isinstance(fx_node.meta['source_fn'][1], (type, str)):
                node_type = NodeOp.module_api
            elif callable(fx_node.meta['source_fn'][1]):
                node_type = NodeOp.function_api
            else:
                print_error_log(f'unknown op for {str(fx_node)}')
        elif fx_node.op == "output":
            node_type = NodeOp.output
        else:
            print_error_log(f'unknown op for {str(fx_node)}')
        return node_type
    
    def _get_forward_stack_info(self, node: fx.Node):
        default_info = self._get_default_stack(True)
        if not node.meta:
            return default_info
        dynamo_stack_info = node.meta.get("nn_module_stack", {})
        stack_info = [
            (key, dynamo_stack_info.get(key)[1].__name__) for key in dynamo_stack_info
        ]
        return default_info + stack_info
    
    def _get_backward_stack_info(self, node: fx.Node):
        stack = self._get_default_stack(False)
        # 获得他即将获得node_id
        op = DynamoParser.get_type(node)
        this_id = IdManager.get_next_id(op)
        # 根据node_id找到对应的正向算子
        pair_id = IdManager.find_pair_id(this_id)
        if not pair_id or pair_id not in self.graph.node_map:
            print_warn_log(f'{this_id} pair id not found')
            return stack
        f_node = self.graph.node_map.get(pair_id)
        # 根据正向算子的调用栈生成对应的反向调用栈
        stack.clear()
        if f_node:
            f_node = f_node.upnode
        while f_node and not self.graph._is_root(f_node) :
            stack.append((f_node.id + 'b', f_node.type))
            f_node = f_node.upnode
        stack.reverse()
        return stack
