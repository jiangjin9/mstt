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
from tool.log import print_warn_log
from tool.id_manager import IdManager


class DynamoParser(GraphParser):
    def __init__(self):
        super(DynamoParser, self).__init__()
    
    def parse(self, trace_out, model_class):
        f_graph = trace_out[0]
        self.graph = Graph()
        self.graph.root = self._add_module('', model_class.__name__)
        self._parse_forward(trace_out[0])
        if not trace_out[1]:
            return self.graph
        # 開始解析我們的反向數據
        self._parse_backward(trace_out[1])
        return self.graph

    def _parse_forward(self, f_graph):
        for raw_node in f_graph.nodes:
            stack_info = self.get_stack_info(raw_node)
            self._update_stack(stack_info)
            node_op = self.get_op(raw_node)
            node_type = self.get_type(raw_node)
            raw_id = str(raw_node)
            self._add_node(node_op, node_type, raw_id)
        for raw_node in f_graph.nodes:
            # todo
            # 这个id怎么获取，讨论讨论
            raw_id = str(raw_node)
            if raw_id not in self.graph.rawid_map:
                continue
            node_id = self.graph.rawid_map.get(raw_id).id
            for arg in raw_node.args:
                # todo
                # 为啥呢,有没有影响
                if isinstance(arg, tuple):
                    arg = arg[0]
                arg_id = str(arg)
                # todo
                # 爲啥要跳過
                if arg_id not in self.graph.rawid_map:
                    continue
                self._connect(self.graph.rawid_map.get(arg_id).id, node_id)

    # todo
    # 重複代碼整理
    def _parse_backward(self, b_graph):
        last_nodes = self.graph.get_output_nodes()
        for raw_node in b_graph.nodes:
            if str(raw_node) in self.graph.rawid_map:
                continue
            stack_info = self.get_stack_info(raw_node, False)
            self._update_stack(stack_info, is_forward=False)
            node_op = self.get_op(raw_node)
            node_type = self.get_type(raw_node)
            raw_id = str(raw_node)
            self._add_node(node_op, node_type, raw_id, is_forward=False)
        for raw_node in b_graph.nodes:
            # todo
            # 这个id怎么获取，讨论讨论
            raw_id = str(raw_node)
            if raw_id not in self.graph.rawid_map:
                continue
            this_node = self.graph.rawid_map.get(raw_id)
            if this_node.is_forward:
                continue
            node_id = this_node.id
            for arg in raw_node.args:
                # todo
                # 为啥呢,有没有影响
                if isinstance(arg, tuple):
                    arg = arg[0]
                arg_id = str(arg)
                if arg_id not in self.graph.rawid_map:
                    continue
                self._connect(self.graph.rawid_map.get(arg_id).id, node_id)

    def get_stack_info(self, node:fx.Node, is_forward=True):
        if is_forward:
            return DynamoParser._get_forward_stack_info(node)
        else:
            return self._get_backward_stack_info(node)

    @staticmethod
    def get_type(fx_node:fx.Node):
        node_str = str(fx_node).lower()
        if fx_node.op == "placeholder":
            return node_str
        elif fx_node.op == "call_function":
            splits = node_str.split('_')
            if len(splits) >= 2 and splits[-1].isdigit():
                result = "_".join(splits[:-1])
                return result.lower()
            else:
                return node_str
        elif fx_node.op == "output":
            return "output"
        else:
            return "default"
    
    @staticmethod
    def get_op(fx_node:fx.Node):
        str_map = {"placeholder":NodeOp.param, "call_function":NodeOp.function, "output": NodeOp.default}
        return str_map.get(fx_node.op, NodeOp.default)
    
    @staticmethod
    def _get_forward_stack_info(node:fx.Node):
        if not node.meta:
            return []
        dynamo_stack_info = node.meta.get("nn_module_stack", {})
        stack_info = [
            (key, dynamo_stack_info.get(key)[1].__name__)  for key in dynamo_stack_info
        ]
        return stack_info
    
    def _get_backward_stack_info(self, node:fx.Node):
        # 獲得他會獲得的id
        op = DynamoParser.get_type(node)
        this_id = IdManager.get_next_id(op)
        # 拿到對應的正向算子
        pair_id =  IdManager.find_pair_id(this_id)
        if not pair_id or pair_id not in self.graph.node_map:
            print_warn_log(f'{this_id} pair id not found')
            return []
        f_node = self.graph.node_map.get(pair_id)
        # 拿到正向算子的調用沾
        stack = []
        if f_node:
            f_node = f_node.upnode
        while f_node and self.graph._is_root(f_node) :
            stack.append((f_node.id+'b', f_node.type))
            f_node = f_node.upnode
        stack.reverse()
        return stack

