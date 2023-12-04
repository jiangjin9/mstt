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

import functools
import os

from .constant import Constant


class Utils:
    @staticmethod
    def get_dtype_size(dtype_str):
        """
        Returns the size of the data type in bytes.
        """
        return Constant.DTYPE_SIZE_MAP.get(dtype_str.lower(), 0)

    @staticmethod
    def get_element_count(shape):
        """
        Returns the number of elements of the given data type.
        """
        return functools.reduce(lambda x, y: int(x) * int(y), shape)

    @staticmethod
    def shape_str_to_tuple(ori_str):
        if not isinstance(ori_str, str):
            return []
        s = ori_str.strip('"')
        s = s.strip(';')
        if not s:
            return []
        pairs = s.split(';')
        tuple_result = []
        for pair in pairs:
            pair = pair.strip(";")
            elements = pair.split(',')
            t = tuple(int(e) if "" != e else 0 for e in elements)
            tuple_result.append(t)
        return tuple(tuple_result)

    @staticmethod
    def dtype_str_to_tuple(ori_str):

        if not isinstance(ori_str, str):
            return []

        s = ori_str.strip('"')
        s = s.strip(';')

        if not s:
            return []

        pairs = s.split(';')
        return tuple(pairs)


    @staticmethod
    def str_to_float(s):
        if not isinstance(s, str):
            return 0.0
        try:
            return float(s)
        except ValueError:
            return 0.0
