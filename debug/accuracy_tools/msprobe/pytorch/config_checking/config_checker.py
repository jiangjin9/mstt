# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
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
import shutil

import torch
import torch.distributed as dist

from msprobe.core.common.file_utils import load_json, split_zip_file_path, create_directory, extract_zip, make_dir
from msprobe.pytorch.config_checking.checkers.base_checker import PackInput
from msprobe.pytorch.config_checking.utils.utils import config_checking_print



class ConfigChecker:
    checkers = {}
    pre_forward_fun_list = []

    def __init__(self, config_filepath, model=None):
        if model and not isinstance(model, torch.nn.Module):
            raise Exception(f"{model} is not a torch.nn.Module")
        config_dict = load_json(config_filepath)
        self.pack_input = PackInput(config_dict, model)
        file_path, file_name = split_zip_file_path(self.pack_input.output_zip_path)
        if not os.path.exists(file_path):
            create_directory(file_path)
            self.pack()
        else:
            if os.path.exists(self.pack_input.output_zip_path):
                raise Exception("The output file path already exist!")
            self.pack()


    @staticmethod
    def compare(bench_zip_path, cmp_zip_path, outpath):
        if os.path.exists(outpath):
            shutil.rmtree(outpath)
        bench_dir = os.path.join(outpath, "bench")
        cmp_dir = os.path.join(outpath, "cmp")
        extract_zip(bench_zip_path, bench_dir)
        config_checking_print(f"extract zip file {bench_zip_path} to {bench_dir}")
        extract_zip(cmp_zip_path, cmp_dir)
        config_checking_print(f"extract zip file {cmp_zip_path} to {cmp_dir}")

        output_dir = os.path.join(outpath, "output")
        make_dir(output_dir)
        for checker in ConfigChecker.checkers.values():
            checker.compare_ex(bench_dir, cmp_dir, output_dir)
        config_checking_print(f"config checking result save to {os.path.realpath(output_dir)}")


    def pack(self):
        config_checking_print(f"pack result zip path {os.path.realpath(self.pack_input.output_zip_path)}")
        if dist.is_initialized() and dist.get_rank() == 0:
            config_checking_print(f"pack result zip path {self.pack_input.output_zip_path}")
            if os.path.exists(self.pack_input.output_zip_path):
                os.remove(self.pack_input.output_zip_path)

        def hook(model, args, kwargs):
            for collect_func in self.pre_forward_fun_list:
                collect_func(model, args, kwargs)
            config_checking_print(f"!!! Exit at beginning of first step. Don't worry, it's as expected. !!!")
            raise Exception(f"!!! Exit at beginning of first step. Don't worry, it's as expected. !!!")

        if self.pack_input.model:
            self.pack_input.model.register_forward_pre_hook(hook, with_kwargs=True)
        for checker in ConfigChecker.checkers.values():
            if checker.input_needed and not getattr(self.pack_input, checker.input_needed):
                continue
            if dist.is_initialized() and dist.get_rank() != 0 and not checker.multi_rank:
                continue
            checker.pack(self.pack_input)


def register_checker_item(key, cls=None):
    if cls is None:
        # 无参数时，返回装饰器函数
        return lambda cls: register_checker_item(key, cls)
    ConfigChecker.checkers[key] = cls
    return cls


def register_pre_forward_fun_list(func):
    ConfigChecker.pre_forward_fun_list.append(func)
