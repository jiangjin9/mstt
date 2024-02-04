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

import copy

import torch.fx as fx

from tool.log import print_error_log


class EdgeManager:
    data_list = []

    def __init__(self):
        pass

    @classmethod
    def clear(cls):
        cls.data_list.clear()

    @classmethod
    def init_data_flow(cls):
        cls.data_list.append({})
        return len(cls.data_list) - 1
    
    @classmethod
    def get_edge(cls, edge_id):
        if edge_id >= len(cls.data_list):
            print_error_log("Index out of range in EdgeManger")
            return {}
        return str(cls.data_list[edge_id])
    
    @classmethod
    def set_edge(cls, edge_id, data):
        if edge_id >= len(cls.data_list):
            print_error_log("Index out of range in EdgeManger")
            return
        cls.data_list[edge_id] = copy.deepcopy(data)
    
    @classmethod
    def get_yaml_dicts(cls):
        return EdgeManager.data_list

    @staticmethod
    def get_edge_pairs(inode, onode):
        istack = []
        while inode:
            istack.append(inode)
            inode = inode.upnode
        ostack = []
        while onode:
            ostack.append(onode)
            onode = onode.upnode
        pairs = []
        while istack or ostack:
            if istack:
                inode = istack.pop()
            if ostack:
                onode = ostack.pop()
            if (inode.id == onode.id):
                continue
            pairs.append((inode, onode))
        return pairs
