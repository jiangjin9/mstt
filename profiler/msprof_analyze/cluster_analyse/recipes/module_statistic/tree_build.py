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

import os
from collections import defaultdict, deque

import pandas as pd
from msprof_analyze.prof_common.logger import get_logger

logger = get_logger()


class NodeType:
    MODULE_EVENT_NODE = 0
    CPU_OP_EVENT = 1
    KERNEL_EVENT = 2


class TreeNode:
    def __init__(self, start, end, node_type, name):
        self.start = start
        self.end = end
        self.node_type = node_type
        self.name = name
        self.children = []

    def add_child(self, node):
        self.children.append(node)


class TreeBuilder:
    """树构建和遍历的通用工具类"""

    @staticmethod
    def create_tree_nodes_from_df(df, node_type, start_col, end_col, name_col):
        """从DataFrame创建树节点列表"""
        if df is None or df.empty:
            return []
        return [
            TreeNode(row[start_col], row[end_col], node_type, row[name_col])
            for _, row in df.iterrows()
        ]

    @staticmethod
    def build_tree_from_events(events, global_start=None, global_end=None):
        """从事件列表构建树结构"""
        if not events:
            logger.error("Empty events, skipping tree build")
            return None

        # 按开始时间升序、结束时间降序排序
        events.sort(key=lambda x: (x.start, -x.end))

        # 创建根节点
        if global_start is None or global_end is None:
            global_start = min(event.start for event in events)
            global_end = max(event.end for event in events)
        root = TreeNode(global_start, global_end, NodeType.MODULE_EVENT_NODE, "")

        # 构建树结构
        stack = [root]
        for event in events:
            # 对于CPU_OP_EVENT节点，只能添加到MODULE_EVENT_NODE类型的父节点下
            if event.node_type == NodeType.CPU_OP_EVENT:
                # 找到最近的MODULE_EVENT_NODE类型的父节点
                while (stack[-1].node_type != NodeType.MODULE_EVENT_NODE or
                       stack[-1].start > event.start or
                       stack[-1].end < event.end):
                    stack.pop()
            else:
                # 对于MODULE_EVENT_NODE节点，正常查找父节点
                while stack[-1].start > event.start or stack[-1].end < event.end:
                    stack.pop()

            stack[-1].add_child(event)

            # 只有MODULE_EVENT_NODE节点才能入栈，CPU_OP_EVENT不入栈
            if event.node_type == NodeType.MODULE_EVENT_NODE:
                stack.append(event)

        return root

    @staticmethod
    def traverse_module_tree(root_node, callback, max_traverse_depth=20):
        """遍历模块树并执行回调函数"""

        def _traverse(node, module_deque, depth=0):
            if depth > max_traverse_depth:
                logger.warning(f"Max traversal depth {max_traverse_depth} reached, traversal stopped. "
                               f"Some information may be lost")
                return
            if node.node_type != NodeType.MODULE_EVENT_NODE:
                return

            for child in node.children:
                if child.node_type == NodeType.MODULE_EVENT_NODE:
                    module_deque.append(node.name)
                    _traverse(child, module_deque, depth + 1)
                    module_deque.pop()
                else:
                    callback(node, child, module_deque.copy())

        _traverse(root_node, deque(), 0)
