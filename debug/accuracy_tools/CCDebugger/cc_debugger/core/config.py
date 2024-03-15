#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import os
from pathlib import Path
from typing import List
from loguru import logger

from cc_debugger.core.enums import CCDMode
from cc_debugger.core.settings.base import NPUEnv, GPUEnv, BaseEnv


class CCDConfig:
    def __init__(self):
        # 是否运行，指的是进行插桩后是否运行提精度、添加扰动等对输入输出进行处理的操作
        # 全局配置`ccd_flag`设置的只是是否进行插桩
        self.is_running: bool = False
        # 待测api列表
        self.test_apis: List[str] = []
        self.current_step: int = -1
        self.check_dir: Path = base_settings.root_dir.joinpath('check')
        self.fig_dir: Path = base_settings.root_dir.joinpath('fig')
        self.statistic_dir: Path = base_settings.root_dir.joinpath('statistic')
        self.api_preheat: dict = dict()
        self.api_thd: dict = dict()
        self.api_compare: dict = dict()
        self.preheat_dir: Path = base_settings.root_dir.joinpath('preheat')

    @staticmethod
    def configure_logger() -> None:
        """
        配置日志

        :return:
        """
        os_pid = os.getpid()

        def log_format(record):
            record['extra']['pid'] = os_pid
            format_string = '{time:YYYY-MM-DD HH:mm:ss} | {level} | [{extra[pid]}] | ' \
                            '{module}.{function}:{line} - {message}\n'
            return format_string.format(**record)

        logger.remove()
        logger.add(base_settings.root_dir.joinpath("ccd.log"), level=base_settings.log_level, format=log_format)


base_settings = BaseEnv()
device_settings = {
    CCDMode.NPU: NPUEnv(),
    CCDMode.GPU: GPUEnv(),
    CCDMode.CPU: base_settings
}
config = CCDConfig()
config.configure_logger()
