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

from graph.base_node import BaseNode
from graph.node_op import NodeOp
from tool.id_manager import IdManager


class TestBaseNodeCase(unittest.TestCase):
    def setUp(self):
        IdManager.clear()
        self.test_node1 = BaseNode(NodeOp.module, "module_test")
        self.test_node2 = BaseNode(NodeOp.function_api, "api_test")
        self.test_node3 = BaseNode(NodeOp.function_api, "api_test", up_node=self.test_node1)
        self.test_node4 = BaseNode(NodeOp.function_api, "api_test", up_node=None, is_forward=False)
    
    def test_init_id(self):
        self.assertEqual(self.test_node2.id, "api_test_0")
        self.assertEqual(self.test_node3.id, "api_test_1")
    
    def test_update_subnode(self):
        self.assertEqual(len(self.test_node1.subnodes), 1)
        node = self.test_node1.subnodes[0]
        self.assertEqual(node.id, self.test_node3.id)
    
    def test_get_info(self):
        info1 = self.test_node1.get_info()
        self.assertIn("module", info1)
        info2 = self.test_node4.get_info()
        self.assertIn("(b)", info2)
    
    def test_add_data_flow(self):
        edge_id = BaseNode.add_data_flow(None, None)
        self.assertEqual(edge_id, -1)
        edge_id = BaseNode.add_data_flow(self.test_node2, self.test_node2)
        self.assertEqual(edge_id, -1)
        edge_id = BaseNode.add_data_flow(self.test_node2, self.test_node3)
        self.assertEqual(edge_id, 0)
        edge_id = BaseNode.add_data_flow(self.test_node2, self.test_node3)
        self.assertEqual(edge_id, 1)
        edge_id = BaseNode.add_data_flow(self.test_node2, self.test_node3, edge_id)
        self.assertEqual(edge_id, 1)
    
    def test_add_direction_pair(self):
        BaseNode.add_direction_pair(None, None)
        BaseNode.add_direction_pair(self.test_node2, self.test_node4)
        self.assertNotEqual(self.test_node2.pair, None)
    
    def tearDown(self):
        del self.test_node1
        del self.test_node2
        del self.test_node3
        del self.test_node4
