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
import json

from msprobe.pytorch.config_checking.checkers.base_checker import BaseChecker
from msprobe.pytorch.config_checking.utils.packing import create_file_in_zip
from msprobe.pytorch.config_checking.utils.utils import load_json, load_yaml, merge_keys, write_content_to_file
from msprobe.pytorch.config_checking.config_checker import register_checker_item
from msprobe.pytorch.config_checking.utils.utils import config_checking_print


dirpath = os.path.dirname(__file__)
env_yaml_path = os.path.join(dirpath, "../resource/env.yaml")


def collect_env_data():
    result = {}
    for key, value in os.environ.items():
        result[key] = value
    return result


def compare_env_data(npu_path, bench_path):
    error_message = ""
    warning_message = ""
    necessary_env = load_yaml(env_yaml_path)
    npu_data = load_json(npu_path)
    bench_data = load_json(bench_path)
    for _, value in necessary_env.items():
        npu_env_name = value[0]["name"]
        npu_value = npu_data.get(npu_env_name) if npu_data.get(npu_env_name) else value[0]["default_value"]
        if len(value) == 1:
            warning_message += f"only npu has this env, npu_env_name:{npu_env_name}, npu_value:{npu_value}\n"
            continue
        bench_env_name = value[1]["name"]
        bench_value = bench_data.get(bench_env_name) if bench_data.get(bench_env_name) else value[1]["default_value"]
        if npu_value != bench_value:
            error_message += (f"npu_env_name:{npu_env_name}, npu_value:{npu_value}, bench_env_name:{bench_env_name}, "
                              f"bench_value:{bench_value}\n")
    return error_message, warning_message


@register_checker_item("env")
class EnvArgsChecker(BaseChecker):
    input_needed = "need_env_args"

    target_name_in_zip = "env_data.txt"
    result_filename = "env_args_check_result.txt"

    @staticmethod
    def pack(pack_input):
        output_zip_path = pack_input.output_zip_path
        env_args_dict = collect_env_data()
        create_file_in_zip(output_zip_path, EnvArgsChecker.target_name_in_zip, json.dumps(env_args_dict, indent=4))
        config_checking_print(f"add env args to zip")

    @staticmethod
    def compare(bench_dir, cmp_dir, output_path):
        bench_env_data = os.path.join(bench_dir, EnvArgsChecker.target_name_in_zip)
        cmp_env_data = os.path.join(cmp_dir, EnvArgsChecker.target_name_in_zip)
        env_error_message, env_warning_message = compare_env_data(bench_env_data, cmp_env_data)
        output_filepath = os.path.join(output_path, EnvArgsChecker.result_filename)
        result = f"-env_error_message:\n{env_error_message}\n-env_warning_message:\n{env_warning_message}"
        write_content_to_file(result, output_filepath)
