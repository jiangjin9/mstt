# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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
import logging
import sys
import datetime
from dataclasses import dataclass


# 自定义日志格式
class CustomFormatter(logging.Formatter):
    def __init__(self, name="", time=True, file=True, rank=True, level=True, show_name=True):
        super().__init__()
        self.time = time
        self.file = file
        self.rank = rank
        self.level = level
        self.name = name
        self.show_name = show_name
        if rank:
            global torch
            import torch

    def format(self, record):
        # 自定义格式化字符串
        log_msg = ""

        if self.time:
            # 获取当前时间
            tz = datetime.timezone(datetime.timedelta(hours=8))
            current_time = datetime.datetime.now(tz=tz).strftime('%Y-%m-%d %H:%M:%S')
            log_msg += f"{current_time} "

        if self.rank:
            # 获取GPU rank号
            gpu_rank = '-' if not torch.distributed.is_initialized() else torch.distributed.get_rank()
            log_msg += f"[NPU Rank: {gpu_rank}] "

        if self.file:
            # 获取文件名、函数名、行数
            file_name = record.pathname
            func_name = record.funcName
            line_no = record.lineno
            log_msg += f"{file_name} - {func_name}():{line_no} - "

        if self.show_name:
            log_msg = f"[{self.name}] {log_msg}"

        if self.level:
            log_msg += f"{record.levelname}: "

        log_msg += f"{record.msg}"
        return log_msg


@dataclass
class LoggerConfig:
    level: int = logging.INFO
    time: bool = True
    file: bool = True
    rank: bool = True
    show_level: bool = True
    file_output: str = None
    show_name: bool = False


# 配置logger
def setup_logger(name, logger_config: LoggerConfig = LoggerConfig()):
    level = logger_config.level
    logger = logging.getLogger(name)
    logger.setLevel(level)

    # 创建console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.DEBUG)

    # 设置格式器
    formatter = CustomFormatter(name, logger_config.time, logger_config.file, logger_config.rank,
                                logger_config.show_level, logger_config.show_name)
    ch.setFormatter(formatter)

    # 将handler添加到logger
    logger.addHandler(ch)

    # 创建file handler
    if logger_config.file_output:
        file_handler = logging.FileHandler(logger_config.file_output)
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    logger.propagate = False

    return logger
