#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import os
import shutil
import stat
import sys
from enum import Enum
from pathlib import Path
from logging import Logger
from cleo.commands.command import Command
from cleo.helpers import argument
from loguru import logger


class ToolName(Enum):
    set_up = 'setup'
    tear_down = 'teardown'


class CCDCommand(Command):
    def __init__(self):

        super().__init__()
        self.project_path: Path = Path(__file__).parent.parent
        self.log_name: str = 'torch_plugging'
        self.log_path = self.project_path.joinpath('logs').joinpath(self.log_name + '_{time}.log')
        self.logger: Logger = self._set_logger()
        self.ccd_plugging_dir: Path = self.project_path

    name = "ccd"
    description = "Collection operator api info"
    arguments = [
        argument('name',
                 description='Setup or teardown the ccd tool. support value: setup, teardown. Default value is setup.',
                 optional=True,
                 default='setup')
    ]

    @staticmethod
    def get_del_line(fp, tear_str):
        del_lines = []
        file_line_num = 0
        for i, line in enumerate(fp):
            if line.strip() == tear_str:
                del_lines.append(i)
            file_line_num = i
        if not del_lines:
            raise ValueError("Not Found")
        del_line = del_lines[-1]
        if not tear_str and file_line_num - del_line > 5:
            raise ValueError("Not Found")
        return del_line

    @staticmethod
    def tear_down(file_path, tear_str):
        with open(file_path, 'r') as old_file:
            try:
                del_line = CCDCommand.get_del_line(old_file, tear_str)
            except ValueError:
                return
            old_file.seek(0)
            with open(file_path, 'r+') as new_file:
                current_line = 0
                while current_line < del_line:
                    old_file.readline()
                    current_line += 1

                seek_point = old_file.tell()
                new_file.seek(seek_point, 0)
                old_file.readline()
                next_line = old_file.readline()

                while next_line:
                    new_file.write(next_line)
                    next_line = old_file.readline()
                new_file.truncate()

    def set_up(self, file_path, setup_str):
        # 将ccd代码放入torch源码中
        torch_dir = Path(file_path).parent
        self._move_ccd_plugging_dir(torch_dir)
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND
        mode = stat.S_IWUSR | stat.S_IRUSR | stat.S_IXUSR | stat.S_IRWXG | stat.S_IRGRP | stat.S_IWGRP | stat.S_IXGRP
        with open(file_path, 'r') as f:
            for line in f:
                if setup_str == line.strip():
                    return
        with os.fdopen(os.open(file_path, flags, mode), 'a+') as f:
            f.write("\n")
            f.write(setup_str)

    def handle(self):
        try:
            tool_name = ToolName(self.argument("name"))
        except ValueError as e:
            raise ValueError(
                f"Not Found {self.argument('name')}. expected value in {[t.value for t in ToolName]}") from e
        _torch_path = None
        for p in sys.path:
            if os.path.isdir(p) and 'torch' in os.listdir(p):
                _torch_path = os.path.join(p, 'torch')
        if not _torch_path:
            raise FileNotFoundError("Not Found torch")
        _torch_init = os.path.join(_torch_path, '__init__.py')
        if not os.path.exists(_torch_init):
            raise FileNotFoundError("Not Found torch/__init__.py")
        _instrument_str = "import cc_debugger"
        if tool_name == ToolName.set_up:
            self.set_up(_torch_init, _instrument_str)
        if tool_name == ToolName.tear_down:
            CCDCommand.tear_down(_torch_init, _instrument_str)
            CCDCommand.tear_down(_torch_init, '')

    def _set_logger(self) -> Logger:
        """
        设置日志记录器

        :return:
        """
        logger.add(self.log_path.as_posix(), filter=lambda record: record['extra']['name'] == self.log_name)
        return logger.bind(name=self.log_name)

    def _move_ccd_plugging_dir(self, torch_root_dir):
        """
        将ccd_debugger文件夹复制到Pytorch包根目录下面
        :param torch_root_dir: torch的根路径

        :return:
        """
        torch_ccd_plugging_dir = torch_root_dir.parent.joinpath("cc_debugger")
        # 3.7版本的python的shutil.copytree不支持参数dirs_exist_ok 需要先将文件夹删除再复制过去
        if os.path.exists(torch_ccd_plugging_dir):
            shutil.rmtree(torch_ccd_plugging_dir)
        shutil.copytree(self.ccd_plugging_dir, torch_ccd_plugging_dir)
        self.logger.info('The directory [cc_debugger] has been copied.')
