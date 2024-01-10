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
from tool.dynamo_parser import DynamoParser
from graph.node_op import NodeOp


class BaseNode:
    def __init__(self, input_arg, up_node=None):
        if isinstance(input_arg, fx.Node):
            self.op = DynamoParser.get_op(input_arg)
            self.type = DynamoParser.get_type(input_arg)
        elif isinstance(input_arg, str):
            self.op = NodeOp.module
            self.type = input_arg.lower()
        else:
            self.op = NodeOp.default
            self.type = "default"
        self.id = IdManager.get_id(self.type)
        self.data = {}
        self.outputs = []
        self.inputs = []
        self.upnode = up_node
        self.subnodes = []
    
    def __str__(self):
        info = f'id:\t{self.id}'
        return info
    
    def get_info(self):
        info = f'{self.id}\t{self.op}\n'
        for key in self.data:
            info += f'{key}:\t{self.data.get(key)}'
        return info

    def add_output(self, node):
        if node.id == self.id:
            return
        self.outputs.append(node)

    def add_input(self, node):
        if node.id == self.id:
            return
        self.inputs.append(node)

    def add_subnode(self, node):
        if node.id == self.id:
            return 
        self.subnodes.append(node)
