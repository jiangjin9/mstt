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

from argparse import ArgumentParser
from pathlib import Path
from sys import argv

from msprobe.base import BaseCommand, Command, Service
from msprobe.utils.constants import CfgConst, CmdConst, MsgConst, PathConst
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import logger
from msprobe.utils.path import SafePath
from msprobe.utils.toolkits import run_subprocess, set_ld_preload

_DESCRIPTION = """
                                _          
  _ __ ___  ___ _ __  _ __ ___ | |__   ___ 
 | '_ ` _ \/ __| '_ \| '__/ _ \| '_ \ / _ \
 | | | | | \__ \ |_) | | | (_) | |_) |  __/
 |_| |_| |_|___/ .__/|_|  \___/|_.__/ \___|
               |_|                         

msprobe (MindStudio-Probe), [Powered by MindStudio]. 
A set of tools for diagnosing and improving model accuracy on Ascend NPU, 
including API accuracy, args checker, grad tool etc.
"""
_L2COMMAND = "L2command"
_ROOT_LEVEL = 1
_SECEND_LEVEL = 2


class MainCommand(BaseCommand):
    def __init__(self):
        super().__init__()
        self.parser = ArgumentParser(prog="msprobe", description=_DESCRIPTION, formatter_class=self.formatter_class)
        self.subparser = self.parser.add_subparsers(dest=_L2COMMAND)
        self.second_commands = Command.get("msprobe")
        self.subcommand_level = _ROOT_LEVEL

    @property
    def _msprobe_so_path(self):
        current_file = Path(__file__).resolve()
        lib_path = str(current_file.parent.parent / "lib" / "msprobe_c.so")
        return SafePath(lib_path, PathConst.FILE, "r", PathConst.SIZE_500M, ".so").check()

    def add_arguments(self, parse):
        pass

    def register(self):
        for name, cmd_class in self.second_commands.items():
            cmd_parser = self.subparser.add_parser(
                name=name, help=CmdConst.HELP_SERVICE_MAP.get(name), formatter_class=self.formatter_class
            )
            if self.service_key in self.second_commands:
                cmd_class.add_arguments(cmd_parser)
                self.subcommand_level = _SECEND_LEVEL
                self.build_parser(cmd_parser, cmd_class)

    def parse(self):
        return self.parser.parse_args()

    def execute(self, args):
        if len(argv) <= self.subcommand_level:
            self.parser.print_help()
            return
        serv_name = argv[self.subcommand_level - 1]
        if Service.get(serv_name):
            logger.info(f"Preparing to launch {serv_name} service.")
            if args.framework:
                self._set_env(args.framework)
            if not args.msprobex:
                serv = Service(cmd_namespace=args, serv_name=serv_name)
                serv.run_cli()
            else:
                run_subprocess(args.exec)
        else:
            raise MsprobeException(MsgConst.CALL_FAILED, f"The {serv_name} service is not registered. Please check it.")

    def _set_env(self, framework):
        env_func = {CfgConst.FRAMEWORK_MINDIE_LLM: self._set_mindie_llm_env}
        frame_init = env_func.get(framework)
        if frame_init:
            frame_init()
        else:
            raise MsprobeException(MsgConst.CALL_FAILED, f"The {framework} framework is not supported.")

    def _set_mindie_llm_env(self):
        set_ld_preload(self._msprobe_so_path)
