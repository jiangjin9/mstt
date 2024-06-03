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

from ....core.file_check_util import FileOpen


class GraphBuilder:

    @staticmethod
    def export_to_yaml(filename, graph):
        result = {}
        result['root'] = graph.root.id if graph.root else 'None'
        result['node'] = {}
        GraphBuilder._export_dfs(graph.root, result['node'])
        with FileOpen(filename, 'w') as f:
            yaml.dump(data=result, stream=f, allow_unicode=True, encoding='utf-8')

    @staticmethod
    def get_graph_result(graph):
        result = {}
        result['root'] = graph.root.id if graph.root else 'None'
        result['node'] = {}
        GraphBuilder._export_dfs(graph.root, result['node'])
        return result

    @staticmethod
    def export_graphs_to_yaml(filename, graph_n, graph_b, tool_tip):
        result = {}
        result['NPU'] = GraphBuilder.get_graph_result(graph_n)
        result['Bench'] = GraphBuilder.get_graph_result(graph_b)
        result['Tooltip'] = tool_tip
        with FileOpen(filename, 'w') as f:
            yaml.dump(data=result, stream=f, allow_unicode=True, encoding='utf-8')

    @staticmethod
    def _export_dfs(node, result):
        info = node.get_yaml_dict()
        result[node.id] = info
        for subnode in node.subnodes:
            GraphBuilder._export_dfs(subnode, result)
