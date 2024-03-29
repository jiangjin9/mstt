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

from tool.log import print_error_log, print_warn_log


class IdManager:
    type_count = {}
    forward_end = False
    forward_count = {}

    @classmethod
    def get_id(cls, type_name: str, is_forward=True):
        if not is_forward and not cls.forward_end:
            cls.start_backward()
        if type_name not in cls.type_count: 
            cls.type_count[type_name] = -1
        cls.type_count[type_name] += 1
        return f'{type_name}_{cls.type_count.get(type_name)}'
    
    @classmethod
    def get_next_id(cls, type_name: str):
        if type_name in cls.type_count:
            next_cnt = cls.type_count.get(type_name) + 1
        else:
            next_cnt = 0
        return f'{type_name}_{next_cnt}'
    
    @classmethod
    def start_backward(cls):
        if cls.forward_end:
            return
        cls.forward_end = True
        for key in cls.type_count:
            cls.forward_count[key] = cls.type_count.get(key)
    
    @classmethod
    def find_pair_id(cls, node_id):
        splits = node_id.split('_')
        if len(splits) < 2:
            print_error_log('error in find_forward_id')
            return ''
        type_count = int(splits[-1])
        node_type = "_".join(splits[:-1])
        if node_type not in cls.forward_count:
            print_warn_log(f'{node_id} type not found in forward_count')
            return ''
        base_cnt = cls.forward_count.get(node_type)
        if type_count >= 2 * (base_cnt + 1) or type_count < 0:
            print_error_log('cnt is too big or small')
            return ''
        return f'{node_type}_{2 * base_cnt + 1 - type_count}'

    @classmethod
    def clear(cls):
        cls.type_count.clear()
        cls.forward_count.clear()
        cls.forward_end = False
