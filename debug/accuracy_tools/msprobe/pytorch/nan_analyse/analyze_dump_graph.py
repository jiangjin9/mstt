# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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
from typing import Dict, List, Set, Optional, Tuple, Callable
from enum import Enum
from dataclasses import dataclass
from collections import defaultdict, deque

from msprobe.core.common.log import logger
from msprobe.pytorch.nan_analyse.api_info import APIInfo
from msprobe.pytorch.nan_analyse.pre_process_dump_data import process_on_all_ranks


class NodeType(Enum):
    COMPUTE = "compute"
    SEND = "send"
    RECV = "recv"
    COLLECTIVE = "collective"


class EdgeType(Enum):
    SEQUENTIAL = "sequential"
    COMMUNICATION = "communication"


@dataclass
class Node:
    node_id: str  # (rank_id:api_name)
    rank: int
    api_info: APIInfo
    node_type: NodeType

    def __hash__(self):
        return hash(self.node_id)

    def __eq__(self, other):
        return isinstance(other, Node) and self.node_id == other.node_id

    def __str__(self):
        return self.node_id


class Edge:
    def __init__(self, src: Node, dst: Node, edge_type: EdgeType = EdgeType.SEQUENTIAL):
        self.src = src
        self.dst = dst
        self.edge_type = edge_type
        self.edge_id = self.__generate_edge_name()

    def __generate_edge_name(self):
        return f'{self.src.node_id}_{self.dst.node_id}'


class DistributedComputeGraph:
    def __init__(self):
        self.nodes: Dict[str, Node] = {}
        self.edges: Dict[str, Edge] = {}
        self.adj_list: Dict[Node, List[Node]] = defaultdict(list)
        self.rank_to_nodes: Dict[int, List[Node]] = {}
        # 添加入度统计
        self.in_degrees: Dict[Node, int] = defaultdict(int)

    def add_node(self, node: Node):
        self.nodes[node.node_id] = node
        if not self.rank_to_nodes.get(node.rank):
            self.rank_to_nodes[node.rank] = []
        self.rank_to_nodes[node.rank].append(node)

    def add_edge(self, src: Node, dst: Node, edge_type: EdgeType = EdgeType.SEQUENTIAL):
        edge = Edge(src, dst, edge_type)
        # 边去重
        if self.edges.get(edge.edge_id):
            return
        self.edges[edge.edge_id] = edge
        self.adj_list[src].append(dst)
        # 更新入度
        self.in_degrees[dst] += 1

    def get_node(self, node_id: str) -> Optional[Node]:
        return self.nodes.get(node_id)

    def get_nodes_by_rank(self, rank_id: int) -> List[Node]:
        return self.rank_to_nodes.get(rank_id, [])

    def get_start_nodes(self) -> List[Node]:
        """获取所有入度为0的节点或者每个rank上首个节点"""
        start_nodes = [node for node in self.nodes.values() if self.in_degrees[node] == 0]
        if not start_nodes:
            return self._get_first_nodes()
        return start_nodes

    def _get_first_nodes(self):
        first_nodes = []
        for rank in self.rank_to_nodes.keys():
            first_nodes.extend(self.__get_first_node_by_rank(rank))
        return first_nodes

    def __get_first_node_by_rank(self, rank):
        nodes = self.rank_to_nodes.get(rank, [])
        if not nodes:
            return []
        return nodes[:1]


class GraphBuilder:
    @staticmethod
    def create_node(rank: int, api_info: APIInfo) -> Node:
        node_id = f"{rank}:{api_info.api_name}"

        if api_info.is_communication_op:
            if "send" in api_info.api_name.lower():
                node_type = NodeType.SEND
            elif "recv" in api_info.api_name.lower():
                node_type = NodeType.RECV
            else:
                node_type = NodeType.COLLECTIVE
        else:
            node_type = NodeType.COMPUTE

        return Node(node_id, rank, api_info, node_type)

    @staticmethod
    def build_graph(rank_ops_data: Dict[int, Dict]) -> DistributedComputeGraph:
        graph = DistributedComputeGraph()

        # Step 1: Create all nodes
        rank_nodes: Dict[int, List[Node]] = {}
        for rank, ops in rank_ops_data.items():
            rank_nodes[rank] = []
            for _, api_info in ops.items():
                node = GraphBuilder.create_node(rank, api_info)
                graph.add_node(node)
                rank_nodes[rank].append(node)

        # Step 2: Connect sequential operations within each rank
        for _, nodes in rank_nodes.items():
            for i in range(len(nodes) - 1):
                graph.add_edge(nodes[i], nodes[i + 1], EdgeType.SEQUENTIAL)

        # Step 3: Connect communication operations between ranks
        GraphBuilder._connect_p2p_operations(graph, rank_nodes)
        GraphBuilder._connect_collective_operations(graph, rank_nodes)

        return graph

    @staticmethod
    def _connect_p2p_operations(graph: DistributedComputeGraph, rank_nodes: Dict[int, List[Node]]):
        match_list = []

        for nodes in rank_nodes.values():
            match_list.extend(node for node in nodes if node.node_type in (NodeType.SEND, NodeType.RECV))

        for node in match_list:
            if not node.api_info.pg:
                continue

            for rank in node.api_info.pg:
                if rank == node.api_info.cur_rank:
                    continue

                for candi_node in graph.get_nodes_by_rank(rank):
                    if GraphBuilder._match_comm_ops(node, candi_node):
                        graph.add_edge(node, candi_node, EdgeType.COMMUNICATION)
                        break

    @staticmethod
    def _connect_collective_operations(graph: DistributedComputeGraph, rank_nodes: Dict[int, List[Node]]):
        collective_groups: Dict[str, List[Node]] = defaultdict(list)

        # Group collective operations by their process group
        for nodes in rank_nodes.values():
            for node in nodes:
                if node.node_type == NodeType.COLLECTIVE:
                    group_key = GraphBuilder._get_process_group_key(node.api_info)
                    collective_groups[group_key].append(node)

        # Connect nodes in the same collective operation
        for group in collective_groups.values():
            for i, node_i in enumerate(group):
                for j, node_j in enumerate(group):
                    if i >= j:
                        continue
                    graph.add_edge(node_i, node_j, EdgeType.COMMUNICATION)
                    graph.add_edge(node_j, node_i, EdgeType.COMMUNICATION)  # Bidirectional for collectives

    @staticmethod
    def _match_comm_ops(no1: Node, no2: Node) -> bool:
        return no1.api_info == no2.api_info

    @staticmethod
    def _get_process_group_key(api_info: APIInfo) -> str:
        return api_info.process_group_id


class SortStrategy(Enum):
    CALL_INDEX = "call_index"
    RANK = "rank"
    API_NAME = "api_name"


class GraphTraversal:

    @staticmethod
    def sort_levels(levels: List[List[Node]], strategy: SortStrategy = SortStrategy.CALL_INDEX) -> List[List[Node]]:
        """
        对每一层的节点进行排序
        Args:
            levels: 层次遍历的结果
            strategy: 排序策略
        Returns:
            sorted_levels: 排序后的层次结果
        """
        sort_key = GraphTraversal._get_sort_key(strategy)
        return [sorted(level, key=sort_key) for level in levels]

    @staticmethod
    def bfs_by_level(graph: DistributedComputeGraph) -> List[List[Node]]:
        """
        使用BFS进行层次遍历，返回每一层的节点列表
        Args:
            graph: 分布式计算图
        Returns:
            levels: 每一层节点的列表的列表
        """
        start_nodes = graph.get_start_nodes()
        if not start_nodes:
            return [[]]

        # 记录已访问的节点和它们所在的层级
        visited = {}  # 节点 -> 层级的映射
        current_level = 0
        levels = [[]]  # 初始层包含起始节点
        queue = deque()  # (节点, 层级)的队列

        for n in start_nodes:
            visited[n] = 0
            levels[0].append(n)
            queue.append((n, 0))

        while queue:
            node, level = queue.popleft()

            # 如果遇到新的层级，创建新的层级列表
            if level > current_level:
                current_level = level
                levels.append([])

            # 遍历邻接节点
            for neighbor in graph.adj_list[node]:
                # 如果邻接节点未访问过，或者在更深的层级遇到了它
                if neighbor not in visited or visited[neighbor] > level + 1:
                    visited[neighbor] = level + 1
                    queue.append((neighbor, level + 1))
                    # 将节点添加到对应层级的列表中
                    if len(levels) <= level + 1:
                        levels.append([])
                    if neighbor not in levels[level + 1]:
                        levels[level + 1].append(neighbor)

        return levels

    @staticmethod
    def get_node_info(node: Node) -> str:
        """
        获取节点的详细信息，用于调试和打印
        """
        return (f"Node(id={node.node_id}, rank={node.rank}, call_index={node.api_info.call_index}, "
                f"type={node.node_type.value})")

    @staticmethod
    def print_levels_info(levels: List[List[Node]]):
        """
        打印每一层的节点信息
        """
        logger.info("Level visit results:")
        for i, level in enumerate(levels):
            logger.info(f"level {i}:")
            for node in level:
                logger.info(f"node:  {GraphTraversal.get_node_info(node)}")

    @staticmethod
    def print_cycles_info(cycles: Set[Tuple[Node, Node]]):
        """
        打印检测到的环信息
        """
        logger.info("\n检测到的环:")
        for source, target in cycles:
            logger.info(f"环: {GraphTraversal.get_node_info(source)} -> {GraphTraversal.get_node_info(target)}")

    @staticmethod
    def _get_sort_key(strategy: SortStrategy) -> Callable[[Node], any]:
        """Get the sort key function based on the sorting strategy"""
        if strategy == SortStrategy.CALL_INDEX:
            return lambda node: (node.api_info.call_index, node.rank)
        elif strategy == SortStrategy.RANK:
            return lambda node: node.rank
        elif strategy == SortStrategy.API_NAME:
            return lambda node: node.api_info.api_name
        else:
            return lambda node: node.api_info.call_index  # Default to call_index


def traverse_graph(graph: DistributedComputeGraph, sort_strategy: SortStrategy = SortStrategy.CALL_INDEX):
    levels, cycles = GraphTraversal.bfs_by_level(graph), set()
    sorted_levels = GraphTraversal.sort_levels(levels, sort_strategy)

    GraphTraversal.print_levels_info(sorted_levels)
    GraphTraversal.print_cycles_info(cycles)

    return levels, cycles


def main():
    file_path = 'test_data/all_reduce_data'
    # Load your data as before
    data = process_on_all_ranks(file_path)

    # Build the graph
    graph = GraphBuilder.build_graph(data)

    # Traverse the graph
    _, _ = traverse_graph(graph)


if __name__ == '__main__':
    main()
