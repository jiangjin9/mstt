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

from msprobe.lib.msprobe_c import log

_STAR = "*"
_DEBUG = "DEBUG"
_INFO = "INFO"
_WARNING = "WARNING"
_ERROR = "ERROR"
_TOTAL_CHAR_LENGTH = 80
LOG_LEVEL = [_DEBUG, _INFO, _WARNING, _ERROR]


class Logger:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super(Logger, cls).__new__(cls)
        return cls._instance

    @staticmethod
    def get_level_id(level: str):
        if level.upper() in LOG_LEVEL:
            return LOG_LEVEL.index(level.upper())
        else:
            return LOG_LEVEL.index(LOG_LEVEL[1])

    @staticmethod
    def error(msg):
        log.print_log(LOG_LEVEL.index(_ERROR), msg)

    @staticmethod
    def warning(msg):
        log.print_log(LOG_LEVEL.index(_WARNING), msg)

    @staticmethod
    def info(msg):
        log.print_log(LOG_LEVEL.index(_INFO), msg)

    @staticmethod
    def debug(msg):
        log.print_log(LOG_LEVEL.index(_DEBUG), msg)

    def set_level(self, level: str):
        level_id = self.get_level_id(level)
        log.set_log_level(level_id)


logger = Logger()


def print_log_with_star(info_message: str):
    total_length = _TOTAL_CHAR_LENGTH
    logger.info(_STAR * total_length)
    logger.info(f"{_STAR}{info_message.center(total_length - 2)}{_STAR}")
    logger.info(_STAR * total_length)
