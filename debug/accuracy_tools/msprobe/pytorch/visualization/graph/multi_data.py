# Copyright (c) 2024, Huawei Technologies Co., Ltd.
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

from msprobe.pytorch.visualization.utils import GraphConst


class MultiData:
    def __init__(self):
        self._data = []
        self.set_repeat_time(1)

    def set_repeat_time(self, repeat_time):
        if repeat_time <= 0:
            return
        self._repeat_time = repeat_time
        self._data.clear()
        self._data = [{
            GraphConst.MULTI_DATA_KEY: {},
            GraphConst.MULTI_OUTPUT_KEY: {},
            GraphConst.MULTI_INPUT_KEY: {},
            GraphConst.MULTI_SUGGEST_KEY: {},
        } for _ in range(repeat_time)]
        self.set_index(0)
    
    def get_repeat_time(self):
        return self._repeat_time
    
    def set_index(self, index):
        if index < 0 or index >= self._repeat_time:
            raise Exception('The index is out of range.')
        self._index = index
    
    def get_data(self, key):
        if key not in self._data[self._index]:
            raise Exception(f'{key} is not in the key of MultiData')
        return self._data[self._index].get(key, {})

    def set_data(self, key, value):
        if key not in self._data[self._index]:
            raise Exception(f'{key} is not in the key of MultiData')
        self._data[self._index][key] = value
    
    def to_dict(self, key):
        if key not in self._data[self._index]:
            raise Exception(f'{key} is not in the key of MultiData')
        return [data[key] for data in self._data]
