# Copyright (c) 2025-2025 Huawei Technologies Co., Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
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

import os
import re

from msprobe.utils.constants import MsgConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import logger

_VALID_CHAR = r"^[a-zA-Z0-9_.\-:/]+$"


def check_special_char(value: str):
    if not value:
        return
    if not isinstance(value, str):
        raise MsprobeException(MsgConst.INVALID_DATA_TYPE, f"Not a string: {value}.")
    if not re.match(_VALID_CHAR, value):
        raise MsprobeException(MsgConst.RISK_ALERT, f"Invalid input: contains unsafe characters: {value}.")


class EnvVarManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(EnvVarManager, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        self.prefix = ""

    @staticmethod
    def _log(msg):
        logger.debug(msg)

    def set_prefix(self, prefix):
        self.prefix = prefix

    def get(self, key, default=None, cast_type=None, required=True):
        value = os.environ.get(key, default)
        check_special_char(value)
        self._log(f"Accessed environment variable {key}, Value: {value}.")
        if required and value is None:
            raise MsprobeException(
                MsgConst.REQUIRED_ARGU_MISSING,
                f"Environment variable {key} is required but not set. "
                f"Please check the current environment configuration by `echo ${key}`.",
            )
        if value is not None and cast_type:
            try:
                value = cast_type(value)
                self._log(f"Casted {key} to {cast_type.__name__}, Result: {value}.")
            except Exception as e:
                raise MsprobeException(
                    MsgConst.INVALID_DATA_TYPE, f"Failed to cast environment variable {key} to {cast_type}."
                ) from e
        return value

    def set(self, key, value):
        os.environ[key] = str(value)
        self._log(f"Set environment variable {key} to {value}.")

    def delete(self, key):
        if key in os.environ:
            os.environ.pop(key, None)
            self._log(f"Deleted environment variable {key}.")
        else:
            self._log(f"{key} not found to delete.")

    def list_all(self):
        if self.prefix:
            filtered_env = {k: v for k, v in os.environ.items() if k.startswith(self.prefix)}
            self._log(f"Listed environment variables with prefix {self.prefix}: {filtered_env}.")
            return filtered_env
        else:
            self._log(f"Listed all environment variables: {dict(os.environ)}.")
            return dict(os.environ)


evars = EnvVarManager()
