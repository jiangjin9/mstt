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

from graph.node_op import NodeOp


class DynamoParser:
    @staticmethod
    def get_type(fx_node:fx.Node):
        if fx_node.op == "placeholder":
            return str(fx_node).lower()
        elif fx_node.op == "call_function":
            splits = str(fx_node).split('_')
            if len(splits) >= 2 and splits[-1].isdigit():
                result = "_".join(splits[:-1])
                return result.lower()
            else:
                return str(fx_node).lower()
        elif fx_node.op == "output":
            return "output"
    
    @staticmethod
    def get_id(fx_node:fx.Node):
        fx_name = str(fx_node)
        if "arg" in fx_name:
            fx_name = fx_name.lower()
            return f'{fx_name}_0'
        splits = fx_name.split('_')
        if len(splits) >= 2 and splits[-1].isdigit():
            return fx_name.lower()
        else:
            fx_name = fx_name.lower()
            return f'{fx_name}_0'
    
    @staticmethod
    def get_op(fx_node:fx.Node):
        str_map = {"placeholder":NodeOp.param, "call_function":NodeOp.function, "output": NodeOp.default}
        return str_map[fx_node.op]
    
    @staticmethod
    def get_stack_info(fx_node:fx.Node):
        if not fx_node.meta or "nn_module_stack" not in fx_node.meta:
            return []
        return fx_node.meta["nn_module_stack"]

    @staticmethod
    def get_fx_graph_by_export(net:torch.nn.Module, x:torch.Tensor):
        export_program = export(net, args=(x,))
        fx_graph = export_program.graph
        return fx_graph