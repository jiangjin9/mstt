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

import unittest

from graph.edge_manager import EdgeManager
from graph.base_node import BaseNode
from graph.node_op import NodeOp


class TestEdgeManagerCase(unittest.TestCase):
    def setUp(self):
        EdgeManager.clear()
        self.id1 = EdgeManager.init_data_flow()
        self.id2 = EdgeManager.init_data_flow()
        EdgeManager.set_edge(self.id2, {"data1":1, "data2":2})
    
    def test_init_data_flow(self):
        self.assertEqual(self.id1, 0)
        self.assertEqual(self.id2, 1)
    
    def test_get_edge(self):
        data1 = EdgeManager.get_edge(self.id2)
        self.assertEqual(len(data1), 2)
        data2 = EdgeManager.get_edge(999)
        self.assertEqual(len(data2), 0)
        data3 = EdgeManager.get_edge(self.id1)
        self.assertEqual(len(data3), 0)
    
    def test_get_edge_pairs(self):
        node1_0 = BaseNode(NodeOp.function_api, "add")
        node1_1 = BaseNode(NodeOp.function_api, "add", up_node=node1_0)
        node2_0 = BaseNode(NodeOp.function_api, "add")
        node2_1 = BaseNode(NodeOp.function_api, "add", up_node=node2_0)
        node2_2 = BaseNode(NodeOp.function_api, "add", up_node=node2_1)
        pairs = EdgeManager.get_edge_pairs(node1_1, node2_2)
        self.assertEqual(len(pairs), 3)
        # 顶层节点连线
        self.assertEqual(pairs[0][0].id, node1_0.id)
        self.assertEqual(pairs[0][1].id, node2_0.id)
        # 向下一层
        self.assertEqual(pairs[1][0].id, node1_1.id)
        self.assertEqual(pairs[1][1].id, node2_1.id)
        # 最底层，其中node1_1因为无法继续向下，因此暂停
        self.assertEqual(pairs[2][0].id, node1_1.id)
        self.assertEqual(pairs[2][1].id, node2_2.id)
    
    def tearDown(self):
        pass
