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
import torch.fx as fx
from torch.export import export
from torch._functorch.aot_autograd import aot_export_module

from builder.graph_tracer import GraphTracer


class LossWrapper(torch.nn.Module):
    def __init__(self, net, loss, target):
        super(LossWrapper, self).__init__()
        self.net = net
        self.loss = loss
        self.target = target

    def forward(self, x):
        y = self.net(x)
        loss =y.sum()
        #loss = self.loss(y, self.target)
        y = y.detach()
        return (loss, y)


class DynamoTracer(GraphTracer):
    def __init__(self):
        super(DynamoTracer, self).__init__()
    
    def trace(self, net:torch.nn.Module, x:torch.Tensor, loss=None, target=None):
        export_program = export(net, args=(x,))
        f_graph = export_program.graph
        if not loss:
            return (f_graph, b_graph)
        loss_wrapper = LossWrapper(net, loss, target)
        b_graph = aot_export_module(loss_wrapper, (x,), trace_joint=True, output_loss_index=0)[0].graph
        return (f_graph, b_graph)
