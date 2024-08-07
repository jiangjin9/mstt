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

from msprobe.pytorch.visualization.graph.graph import Graph
from msprobe.pytorch.visualization.graph.node_op import NodeOp
from msprobe.pytorch.visualization.utils import load_json_file, load_data_json_file, save_json_file, GraphConst
from msprobe.pytorch.visualization.builder.msprobe_adapter import get_input_output


class GraphBuilder:
    @staticmethod
    def build(construct_path, data_path, model_name='DefaultModel'):
        """
        GraphBuilder的对外提供的构图方法
        Args:
            construct_path: construct.json路径
            data_path: dump.json路径
            model_name: 模型名字，依赖外部输入
        Returns: Graph，代表图的数据结构
        """
        construct_dict = load_json_file(construct_path)
        data_dict = load_data_json_file(data_path)
        graph = Graph(model_name)
        GraphBuilder._init_nodes(graph, construct_dict, data_dict)
        return graph
    
    @staticmethod
    def to_json(filename, graph_n, graph_b=None, tool_tip=None):
        """
        将graph导出成.vis文件的接口
        Args:
            filename: 输出文件路径
            graph_n: Graph
            graph_b: bench Graph，为空是只输出graph_b，不为空会同时输出两个graph，作为对比的结果
            tool_tip: 在对比模型下输出的意见
        """
        result = {}
        if graph_b:
            result[GraphConst.JSON_NPU_KEY] = graph_n.to_dict()
            result[GraphConst.JSON_BENCH_KEY] = graph_b.to_dict()
        else:
            result = graph_n.to_dict()
        if tool_tip:
            result[GraphConst.JSON_TIP_KEY] = tool_tip
        save_json_file(filename, result)
    
    @staticmethod
    def _init_nodes(graph, construct_dict, data_dict):
        for subnode_id, upnode_id in construct_dict.items():
            if upnode_id:
                upnode_op = NodeOp.get_node_op(upnode_id)
                upnode = GraphBuilder._create_or_get_node(graph, data_dict, upnode_op, upnode_id)
            else:
                upnode = graph.root
            node_op = NodeOp.get_node_op(subnode_id)
            GraphBuilder._create_or_get_node(graph, data_dict, node_op, subnode_id, upnode)

    @staticmethod
    def _create_or_get_node(graph, data_dict, op, name, upnode=None):
        if name in graph.node_map:
            node = graph.get_node(name)
        else:
            graph.add_node(op, name, upnode)
            node = graph.get_node(name)
            node_data = data_dict.get(name, {})
            # 添加输入输出数据
            input_data, output_data = get_input_output(node_data, node.id)
            # 更新数据
            node.set_input_output(input_data, output_data)
        # 添加节点
        node.add_upnode(upnode)
        return node