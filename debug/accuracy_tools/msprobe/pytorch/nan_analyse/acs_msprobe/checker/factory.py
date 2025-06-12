# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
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

from acs_msprobe.tools.const import COMPUTEENUM
from acs_msprobe.tools.utils import is_distributed_api


class StaticApiHandlerFactory:
    handlers = {}

    @classmethod
    def register(cls, handler, alias=None):
        if alias is None:
            cls.handlers[handler.__name__] = handler
        else:
            if not isinstance(alias, list):
                alias = [alias]
            for name in alias:
                cls.handlers[name] = handler

    @classmethod
    def create(cls, hander_name, *args, **kwargs):
        if hander_name not in cls.handlers:
            return cls.handlers[hander_name].handle(*args, **kwargs)
        else:
            raise ValueError(f"Handler '{hander_name}' not found.")

    @classmethod
    def dispatch(cls, api_name, *args, **kwargs):
        if not is_distributed_api(api_name):
            return cls.create(COMPUTEENUM.NORMAL_INPUT_ABNORMAL_OUTPUT, *args, **kwargs)

        result = None
        for key in cls.handlers.keys():
            if key in api_name:
                result = cls.create(key, *args, **kwargs)
            if result is not None:
                return result
        return result

    @classmethod
    def reset(cls):
        cls.handlers = {}
