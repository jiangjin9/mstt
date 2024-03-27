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

import queue
from graphviz import Digraph

from graph.graph import Graph
from graph.edge_manager import EdgeManager


class GraphViewer():
    @staticmethod
    def save_pdf(graph, level: int, output_file: str):
        dot = Digraph()
        dot.attr(rankdir='TB')
        node_queue = queue.Queue()
        node_queue.put(graph.root)
        if graph.root.pair:
            node_queue.put(graph.root.pair)
        display_ids = set()
        for _ in range(level + 1):
            GraphViewer._search(display_ids, node_queue)  
        connected = {}
        while not node_queue.empty():
            node = node_queue.get()
            info = node.get_info()
            dot.node(node.id, info, shape='rectangle')
            for edge_id, input_node in node.inputs:
                if input_node.id not in display_ids:
                    continue
                if node.id in connected.get(input_node.id, set()):
                    continue
                edge_info = EdgeManager.get_edge(edge_id)
                dot.edge(input_node.id, node.id, str(edge_info))
                if input_node.id not in connected:
                    connected[input_node.id] = set()
                connected.get(input_node.id).add(node.id)
        dot.render(output_file)
    
    @staticmethod
    def save_full_level_pdf(graph: Graph, output_path):
        level = graph.depth - 1
        for i in range(level):
            GraphViewer.save_pdf(graph, i, f'{output_path}/level_{i}')
    
    @staticmethod
    def save_tree(graph, output_file):
        dot = Digraph()
        dot.attr(rankdir='TB')
        connected = {}
        for node_id in graph.node_map:
            node = graph.node_map.get(node_id)
            info = node.get_info()
            dot.node(node.id, info, shape='rectangle')
            for subnode in node.subnodes:
                dot.edge(node.id, subnode.id, style='dashed')
            for _, input_node in node.inputs:
                if node.id in connected.get(input_node.id, set()):
                    continue
                dot.edge(input_node.id, node.id)
                if input_node.id not in connected:
                    connected[input_node.id] = set()
                connected.get(input_node.id).add(node.id)
        dot.render(output_file)

    @staticmethod
    def _search(display_ids, node_queue):
        display_ids.clear()
        queue_size = node_queue.qsize()
        for _ in range(queue_size):
            node = node_queue.get()
            if len(node.subnodes) == 0:
                node_queue.put(node)
                display_ids.add(node.id)
            else:
                GraphViewer._add_subnodes(display_ids, node_queue, node)

    @staticmethod
    def _add_subnodes(display_ids, node_queue, node):
        for subnode in node.subnodes:
            node_queue.put(subnode)
            display_ids.add(subnode.id)
