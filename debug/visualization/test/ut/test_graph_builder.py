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

import os
import unittest
import torch

from example.test_net import AddThree, LeNet
from graph.graph import Graph
from builder.graph_builder import GraphBuilder
from tool.graph_viewer import GraphViewer
from data.ptdbg_parser import PtdbgParser


class TestGraphBuilderCase(unittest.TestCase):
    def setUp(self):
        pass
    
    def test_addthree_forward(self):
        net = AddThree()
        x = torch.randn((4, 4), requires_grad=True)
        graph = GraphBuilder().build(net, x, need_backward=False)
        if not os.path.exists('./output'):
            os.mkdir('./output')
        GraphBuilder.export_to_yaml('./output/export.yaml', graph)
        GraphViewer.save_full_level_pdf(graph, './output/')
        GraphViewer.save_tree(graph, './output/tree')
        self.assertEqual(graph.depth, 4)
        self.assertEqual(len(graph.node_map), 11)
    
    def test_addthree_backward(self):
        net1 = LeNet()
        net2 = AddThree()
        x1 = torch.randn((3, 32, 32), requires_grad=False)
        output1 = net1(x1)
        output2 = net2(x1)
        net = AddThree()
        x = torch.rand((3, 32, 32), requires_grad=True)
        graph = GraphBuilder().build(net, x, need_backward=True)
        self.assertEqual(graph.depth, 4)
        self.assertEqual(len(graph.node_map), 19)
    
    def test_ptdbg_parser(self):
        net = AddThree()
        x = torch.randn((4, 4), requires_grad=False)
        pkl_path = './test/resources/test.pkl'
        graph = GraphBuilder().build(net, x, need_backward=False, data_path=pkl_path)
        self.assertEqual(graph.depth, 4)
        self.assertEqual(len(graph.node_map), 11)
    
    def tearDown(self):
        pass
