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

import yaml

import torch

from builder.graph_tracer import GraphTracer
from builder.dynamo_tracer import DynamoTracer
from builder.graph_parser import GraphParser
from builder.dynamo_parser import DynamoParser
from data.ptdbg_parser import PtdbgParser
from tool.file_check_util import FileOpen
from graph.edge_manager import EdgeManager


class GraphBuilder():
    def __init__(self):
        self.tracer = DynamoTracer()
        self.parser = DynamoParser()

    def build(self, net: torch.nn.Module, x: torch.Tensor, need_backward=True, data_path=""):
        trace_out = self.tracer.trace(net, x, need_backward)
        model_class = net.__class__
        graph = self.parser.parse(trace_out, model_class)
        if data_path:
            info = PtdbgParser().parse(data_path, graph)
            if info:
                graph.update_info(info)
        return graph
    
    @staticmethod
    def export_to_yaml(filename, graph):
        result = {}
        result['root'] = graph.root.id if graph.root else 'None'
        result['edge'] = EdgeManager.get_yaml_dicts()
        result['node'] = {}
        GraphBuilder._export_dfs(graph.root, result['node'])
        with FileOpen(filename, 'w') as f:
            yaml.dump(data=result, stream=f, allow_unicode=True)
    
    @staticmethod
    def _export_dfs(node, result):
        info = node.get_yaml_dict()
        result[node.id] = info
        for subnode in node.subnodes:
            GraphBuilder._export_dfs(subnode, result)
