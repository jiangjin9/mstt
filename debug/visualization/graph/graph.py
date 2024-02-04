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

from graph.base_node import BaseNode
from tool.log import print_error_log


class Graph:
    def __init__(self):
        self.root = None
        self.recent_node = None
        self.depth = 0
        self.node_map = {}
        self.rawid_map = {}

    def update_info(self, info_map):
        for key in info_map:
            if key not in self.node_map:
                print_error_log(f'{key} not found in node map')
                continue
            node = self.node_map.get(key)
            for sub_key in info_map.get(key):
                info = info_map.get(key).get(sub_key)
                if sub_key != 'input_edge':
                    node.data[sub_key] = info
                else:
                    node.update_edge(info)

    def _is_root(self, node):
        is_foward_root = node.id == self.root.id
        is_backward_root = self.root.pair and node.id == self.root.pair.id
        return is_foward_root or is_backward_root
    
    def get_output_nodes(self):
        if 'output_0' not in self.node_map:
            return []
        outputs = self.node_map.get('output_0').inputs
        return outputs
    
    def __str__(self):
        infos = [f'{str(self.node_map.get(node_id))}' for node_id in self.node_map]
        info = "\n".join(infos)
        return info
