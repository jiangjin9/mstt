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
import re
try:
    import importlib.metadata as metadata
except ImportError:
    import importlib_metadata as metadata

from msprobe.pytorch.config_checking.checkers.base_checker import BaseChecker
from msprobe.pytorch.config_checking.utils.packing import create_file_in_zip
from msprobe.pytorch.config_checking.utils.utils import load_yaml, merge_keys, write_content_to_file
from msprobe.pytorch.config_checking.config_checker import register_checker_item
from msprobe.pytorch.config_checking.utils.utils import config_checking_print
from msprobe.core.common.file_utils import FileOpen

dirpath = os.path.dirname(__file__)
dependpath = os.path.join(dirpath, "../resource/dependency.yaml")


def load_pip_txt(file_path):
    output_dir = {}
    with FileOpen(file_path, 'r', encoding='utf-8') as file:
        lines = file.readlines()
        for line in lines:
            info_list = line.strip().split("=")
            output_dir[info_list[0]] = "" if len(info_list) != 2 else info_list[1]
    return output_dir


def collect_pip_data():
    result = ""
    packages = metadata.distributions()
    for pkg in packages:
        result += f"{pkg.metadata['Name']}={pkg.version}\n"
    return result


def compare_pip_data(npu_path, bench_path):
    error_message = ""
    warning_message = ""
    necessary_dependency = load_yaml(dependpath)["dependency"]
    npu_data = load_pip_txt(npu_path)
    bench_data = load_pip_txt(bench_path)
    key_list = merge_keys(npu_data, bench_data)
    for package in key_list:
        if package in necessary_dependency:
            if npu_data.get(package) and bench_data.get(package) and npu_data.get(package) == bench_data.get(package):
                continue
            error_message += (f"package_name:{package}, npu_version:{npu_data.get(package)}, "
                              f"bench_version:{bench_data.get(package)}\n")
        else:
            if npu_data.get(package) and bench_data.get(package) and npu_data.get(package) == bench_data.get(package):
                continue
            warning_message += (f"package_name:{package}, npu_version:{npu_data.get(package)}, "
                                f"bench_version:{bench_data.get(package)}\n")
    return error_message, warning_message


@register_checker_item("pip")
class PipPackageChecker(BaseChecker):
    input_needed = "need_pip_data"

    target_name_in_zip = "pip_data.txt"
    result_filename = "pip_data_check_result.txt"

    @staticmethod
    def pack(pack_input):
        output_zip_path = pack_input.output_zip_path
        pip_data = collect_pip_data()
        create_file_in_zip(output_zip_path, PipPackageChecker.target_name_in_zip, pip_data)
        config_checking_print(f"add pip info to zip")

    @staticmethod
    def compare(bench_dir, cmp_dir, output_path):
        bench_pip_data = os.path.join(bench_dir, PipPackageChecker.target_name_in_zip)
        cmp_pip_data = os.path.join(cmp_dir, PipPackageChecker.target_name_in_zip)
        pip_error_message, pip_warning_message = compare_pip_data(bench_pip_data, cmp_pip_data)
        output_filepath = os.path.join(output_path, PipPackageChecker.result_filename)
        result = f"-pip_error_message:\n {pip_error_message}\n-pip_warning_message:\n {pip_warning_message}"
        write_content_to_file(result, output_filepath)
