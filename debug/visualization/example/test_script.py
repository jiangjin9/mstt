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

import torch

from example.test_net import AddThree
from graph.graph import Graph
from builder.graph_builder import GraphBuilder
from tool.graph_viewer import GraphViewer
from data.ptdbg_parser import PtdbgParser


if __name__ == '__main__':
    net = AddThree()
    x = torch.randn((4, 4), requires_grad=True)
    graph = GraphBuilder().build(net, x, need_backward=False)

    GraphBuilder.export_to_yaml('./output/export.yaml', graph)
    GraphViewer.save_full_level_pdf(graph, './output/')
    GraphViewer.save_tree(graph, './output/tree')
