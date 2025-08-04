# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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
from dataclasses import dataclass

from msprobe.core.common.const import Const
from msprobe.core.common.log import logger
from msprobe.visualization.utils import GraphConst
from msprobe.visualization.graph.graph import NodeOp, BaseNode
from msprobe.core.common.utils import CompareException


@dataclass
class MergedItems:
    multi_node: BaseNode = None
    start_node: BaseNode = None
    end_node: BaseNode = None


class MultiMapping:

    @staticmethod
    def validate_yaml(yaml_file):
        multi_mapping = {}
        if not yaml_file:
            logger.warning(f'The multi mapping file cannot be empty.')
            return multi_mapping
        if not isinstance(yaml_file, dict):
            logger.warning(f'The multi mapping file format must be a dict.')
            return multi_mapping
        for key, value in yaml_file.items():
            multi_mapping[MultiMapping._split_mapping_str(key)] = MultiMapping._split_mapping_str(value)
        return multi_mapping

    @staticmethod
    def validate_ids_in_graph(node_ids, graph, graph_type=GraphConst.JSON_NPU_KEY):
        in_graph = True
        for node_id in node_ids:
            if node_id not in graph.node_map:
                logger.warning(f'{node_id} does not exist in the {graph_type} graph, and the mapping is not effective.')
                in_graph = False
        return in_graph

    @staticmethod
    def get_merged_nodes_data(node_ids: (list, tuple), dump_data: dict, multi_node_id: str):
        if len(node_ids) < 2:
            return {}
        multi_node_data = {}
        for k, v in dump_data.get(node_ids[0], {}).items():
            if k in [Const.INPUT, Const.INPUT_ARGS, Const.INPUT_KWARGS]:
                multi_node_data[k] = v
        for k, v in dump_data.get(node_ids[-1], {}).items():
            if k == Const.OUTPUT:
                multi_node_data[k] = v
        return {multi_node_id: multi_node_data}

    @staticmethod
    def replace_param_name(param_name: str, multi_node_id):
        try:
            api, _ = get_name_and_state(param_name)
        except Exception:
            return param_name
        return param_name.replace(api, multi_node_id + Const.SEP)

    @staticmethod
    def merge_nodes(node_ids, graph):
        """
        根据传入的节点名称列表，将列表中的节点合并为一个节点，并取列表中的首节点输入数据作为融合节点的输入，尾节点的输出数据作为融合节点的输出
        Args:
            node_ids: 节点名称列表
            graph: 图

        Returns: 融合节点，首节点，尾节点

        """
        if not node_ids or not isinstance(node_ids, (list, tuple)):
            return MergedItems()
        if len(node_ids) == 1:
            return MergedItems(graph.get_node(node_ids[0]))
        # 根据映射文件中配置的首尾节点id，得到首尾节点id之间的所有节点id列表
        node0 = graph.get_node(node_ids[0])
        node1 = graph.get_node(node_ids[-1])
        if not node0 or not node1:
            return MergedItems()
        current_node_list = node0.upnode.subnodes

        start_index = end_index = 0
        for i, node in enumerate(current_node_list):
            if node.id == node_ids[0]:
                start_index = i
            elif node.id == node_ids[-1]:
                end_index = i

        if start_index > end_index:
            logger.warning(f'{node_ids[0]} and {node_ids[-1]} are in the wrong order, {node_ids[0]} should come first, '
                           f'and the mapping is not effective.')
            return MergedItems()

        current_node_list = current_node_list[start_index:end_index + 1]

        # 创建一个新的节点，作为被映射多个节点的集合，输入使用第一个节点的输入，输出使用最后一个节点的输出
        multi_node_name = GraphConst.MERGE_NODES + Const.SEP + Const.FORWARD \
            if Const.SEP + Const.FORWARD + Const.SEP in node0.id \
            else GraphConst.MERGE_NODES + Const.SEP + Const.BACKWARD
        multi_node_id = graph.add_node(NodeOp.multi_collection, multi_node_name, id_accumulation=True)
        multi_node = graph.get_node(multi_node_id)
        multi_node.subnodes = current_node_list
        multi_node.upnode = node0.upnode
        # 重新确立父子关系
        for node in current_node_list:
            node.upnode = multi_node

        multi_node.upnode.subnodes[start_index:end_index + 1] = [multi_node]

        # 给节点添加输入输出数据, parameters信息不添加, 因为多对多节点之间的parameters的shape会不一致导致无法比对
        input_data = {}
        output_data = {}
        for key, value in node0.input_data.items():
            if any(s in key for s in [Const.INPUT, Const.INPUT_ARGS, Const.INPUT_KWARGS]):
                input_data[MultiMapping.replace_param_name(key, multi_node_id)] = value
        for key, value in node1.output_data.items():
            output_data[MultiMapping.replace_param_name(key, multi_node_id)] = value
        multi_node.input_data = input_data
        multi_node.output_data = output_data

        return MergedItems(multi_node, node0, node1)

    @staticmethod
    def get_dump_data_name(merged_items, full_param_name):
        """
        根据节点参数名称，从融合节点信息中获取此参数的真实数据名称
        Args:
            merged_items: 融合节点信息
            full_param_name: 参数名称，例如Module.layer.Linear.forward.0.input.0

        Returns: 真实数据名称，例如Module.layer.Linear.forward.0.input.0.pt

        """
        try:
            _, state = get_name_and_state(full_param_name)
        except Exception:
            return "-1"
        node = merged_items.multi_node
        # 如果是融合节点，那么其真实数据的存盘data_name需要从融合节点的首节点和尾节点中获取
        if node.op == NodeOp.multi_collection:
            data = merged_items.end_node.output_data \
                if Const.OUTPUT == state \
                else merged_items.start_node.input_data
        else:
            data = node.output_data \
                if Const.OUTPUT == state \
                else node.input_data

        return data.get(full_param_name, {}).get("data_name", "-1")

    @staticmethod
    def _split_mapping_str(x: str):
        if Const.COMMA in x:
            split_list = x.split(Const.COMMA)
            return split_list[0].strip(), split_list[-1].strip()
        return (x.strip(),)


def get_name_and_state(name):
    """
    Get api/module name and state
    example:
    name = 'conv2d.forward.1.input.0'
    return: ('conv2d.forward.1.', 'input')

    name = 'Functional.pad.0.backward.output.0'
    return: ('Functional.pad.0.backward.', 'output')

    state type: input, output, kwargs, parameters, parameters_grad
    """
    if not isinstance(name, str):
        logger.error(f'Invalid name: {name}, type should be string, please check.')
        raise CompareException(CompareException.INVALID_API_NAME_ERROR)

    if Const.PARAMS_GRAD in name.split(Const.SEP):
        return name.split(Const.PARAMS_GRAD)[0], Const.PARAMS_GRAD

    split = re.split(Const.REGEX_FORWARD_BACKWARD, name)
    if len(split) < 3:
        logger.error(f'Invalid name string: {name}, can not be split by forward/backward, please check.')
        raise CompareException(CompareException.INVALID_API_NAME_ERROR)
    api = f'{split[0]}.{split[1]}.'
    state_str = split[2]
    match = re.match(r'^(\d+\.)?(input|output|kwargs|parameters)\..+$', state_str)
    if not match:
        raise CompareException(f'Invalid name string: {name}')
    if match.group(1):
        api = f'{api}{match.group(1)}'
    state = match.group(2)
    return api, state
