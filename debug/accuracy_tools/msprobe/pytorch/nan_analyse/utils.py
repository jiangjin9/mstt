# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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
import hashlib
from typing import Any


CHECK_FIELDS = ['Max', 'Min', 'Mean']
OVERFLOW_VALUES = ['inf', '-inf', 'nan']


def singleton(cls):
    """
    :param cls: any class
    :return: singleton handle
    """
    _instance = {}

    def _singleton(*args: any, **kw: any) -> any:
        if cls not in _instance:
            _instance[cls] = cls(*args, **kw)
        return _instance.get(cls)

    return _singleton


def has_nan_inf(value: Any) -> bool:
    """检查值是否包含NaN或Inf"""
    if isinstance(value, dict):
        for k, v in value.items():
            if k in CHECK_FIELDS and str(v).lower() in OVERFLOW_VALUES:
                return True
    return False


def generate_hash(input_string):
    sha256_hash = hashlib.sha256()
    sha256_hash.update(input_string.encode('utf-8'))
    return sha256_hash.hexdigest()
