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

import re
from dataclasses import dataclass, fields
from typing import Dict, Optional

from tinker.profiler.script.profile_space import ScriptArgs
from tinker.utils.logger import LOGGER


@dataclass(frozen=True)
class ProfileArgs(ScriptArgs):
    mbs: int
    algo: int
    model: str

    @property
    def hint(self):
        return self._text(", ", " = ")

    @property
    def file_name(self):
        """组织为profile data的csv名称，需与new_from_file_name匹配，互为逆过程"""
        return f"{self.model}{self._text(pre_split='_')}.csv"

    @property
    def npu_used(self):
        if self.ep:
            return self.tp * self.ep
        return self.tp

    @property
    def is_moe(self):
        return isinstance(self.ep, int) and self.ep > 0

    @classmethod
    def new_from_file_name(cls, file_name: str) -> 'ProfileArgs':
        """从文件名中还原出profile args """
        # 删除.csv后缀
        if file_name.endswith('.csv'):
            file_name = file_name[:-4]
        parts = file_name.strip().split('_')
        profile_args_dict = {k.name: None for k in fields(cls)}  # type: Dict[str, Optional[int]]

        # 解析文件对应的并行策略
        for part in parts:
            match = re.match(r'([a-zA-Z]+)(\d+)', part)
            if match:
                arg_name, value = match.groups()
            else:
                continue
            if arg_name in profile_args_dict:
                profile_args_dict[arg_name] = int(value)

        return cls(**profile_args_dict)

    def update_mbs(self, mbs):
        """支撑一个script内的profile循环 当前功能为 接受要更新的mbs 返回一个新实例"""
        new_dict = self.__dict__
        new_dict.update(dict(mbs=mbs))
        return ProfileArgs(**new_dict)

    def _text(self, pre_split="", post_split=""):
        # todo ep什么时候加 什么时候不加
        exclude_info = {"model", "moe"}
        if 'mixtral' not in self.model:
            exclude_info.add("ep")

        text = ""
        for k, v in self.__dict__.items():
            if k in exclude_info:
                continue
            text += f'{pre_split}{k}{post_split}{v}'
        return text
