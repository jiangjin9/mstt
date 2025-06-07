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

import os
import logging
from rich.logging import RichHandler
from acs_msprobe.tools import const


def get_log_level():
    valid_log_levels = [
        logging.CRITICAL,
        logging.ERROR,
        logging.WARNING,
        logging.INFO,
        logging.DEBUG,
    ]
    log_level = os.getenv(const.ADVISOR_LOG_LEVEL, const.DEFAULT_LOG_LEVEL).upper()
    if not hasattr(logging, log_level):
        raise AttributeError(f"Invalid log level: {log_level}, supported log levels: {valid_log_levels}")
    return log_level


def initialize_logger():
    log_level = get_log_level()
    logging.basicConfig(
        level=log_level,
        format="%(message)s",
        handlers=[RichHandler(show_time=False, show_level=False, show_path=False)]
    )
    _logger = logging.getLogger("rich")
    _logger.setLevel(log_level)
    return _logger


logger = initialize_logger()