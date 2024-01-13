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

from builder.graph_tracer import GraphTracer
from builder.dynamo_tracer import DynamoTracer
from builder.graph_parser import GraphParser
from builder.dynamo_parser import DynamoParser


class GraphBuilder():
    def __init__(self):
        self.tracer = DynamoTracer()
        self.parser = DynamoParser()

    def build(self, net:torch.nn.Module, x:torch.Tensor, loss=None, target=None):
        trace_out  = self.tracer.trace(net, x, loss, target)
        model_class = net.__class__
        graph = self.parser.parse(trace_out, model_class)
        return graph
