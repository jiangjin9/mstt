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
import filecmp
import difflib

from msprobe.pytorch.config_checking.checkers.base_checker import BaseChecker
from msprobe.pytorch.config_checking.utils.packing import DirPacker, add_file_to_zip
from msprobe.pytorch.config_checking.config_checker import register_checker_item
from msprobe.pytorch.config_checking.utils.utils import write_list_to_file
from msprobe.pytorch.config_checking.utils.utils import config_checking_print
from msprobe.pytorch.config_checking.utils.config_compare import CONFIG_EXTENSIONS, ConfigComparator


def is_constructed_file(filepath):
    for suffix in CONFIG_EXTENSIONS:
        if filepath.endswith(suffix):
            return True
    return False


def file_is_identical(filepath1, filepath2):
    return filecmp.cmp(filepath1, filepath2)


def compare_directories(dir1, dir2, output_dir):
    # Create the output directory if it doesn't exist
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    # Walk through the directory trees
    for root1, _, files1 in os.walk(dir1):
        for root2, _, files2 in os.walk(dir2):
            # Find the corresponding directory in the other tree
            rel_path1 = os.path.relpath(root1, dir1)
            rel_path2 = os.path.relpath(root2, dir2)
            if rel_path1 == rel_path2:
                # Create the corresponding directory in the output dir
                output_root = os.path.join(output_dir, rel_path1)
                if not os.path.exists(output_root):
                    os.makedirs(output_root)

                # Compare files in the current directory
                for file1 in files1:
                    file_path1 = os.path.join(root1, file1)
                    file_path2 = os.path.join(root2, file1)
                    if os.path.exists(file_path2):
                        if is_constructed_file(file_path1):
                            diff, has_diff = ConfigComparator().compare(file_path1, file_path2)
                            diff = json.dumps(diff, indent=4)
                        # Compare file contents
                        else:
                            has_diff = not file_is_identical(file_path1, file_path2)
                            if has_diff:
                                with open(file_path1, 'r', encoding='utf-8') as f1, open(file_path2, 'r',
                                                                                         encoding='utf-8') as f2:
                                    diff = difflib.ndiff(f1.readlines(), f2.readlines())
                        if has_diff:
                            diff_file = os.path.join(output_root, f"{file1}.diff")
                            with open(diff_file, 'w', encoding='utf-8') as f:
                                f.writelines(diff)
                    else:
                        # File only exists in dir1, mark as deleted
                        deleted_file = os.path.join(output_root, f"{file1}.deleted")
                        with open(deleted_file, 'w', encoding='utf-8') as f:
                            f.write("File deleted")

                for file2 in files2:
                    file_path2 = os.path.join(root2, file2)
                    if not os.path.exists(os.path.join(root1, file2)):
                        # File only exists in dir2, mark as added
                        added_file = os.path.join(output_root, f"{file2}.added")
                        with open(added_file, 'w', encoding='utf-8') as f:
                            f.write("File added")


def get_all_files(directory):
    file_list = []
    for root, _, files in os.walk(directory):
        for file in files:
            file_path = os.path.relpath(os.path.join(root, file), directory)
            file_list.append(file_path)
    return file_list


def file_suffix_to_label(filepaths):
    add = []
    delete = []
    diff = []
    for filepath in filepaths:
        head, tail = filepath.rsplit('.', 1)
        if tail == 'added':
            add.append(f'[add] {head}')
        if tail == 'deleted':
            delete.append(f'[delete] {head}')
        if tail == 'diff':
            diff.append(f'[diff] {head}')
    return add + delete + diff


@register_checker_item("code")
class CodeChecker(BaseChecker):
    input_needed = "code_path"

    target_name_in_zip = "code"
    result_dirname = "code"
    result_filename = "code_change_summary.txt"

    @staticmethod
    def pack(pack_input):
        code_path = pack_input.code_path
        output_zip_path = pack_input.output_zip_path
        for dirname, pathname in code_path.items():
            if os.path.isdir(pathname):
                DirPacker(pathname, output_zip_path, os.path.join(CodeChecker.target_name_in_zip, dirname))
                config_checking_print(f"add code {dirname} {pathname} to zip")
            elif os.path.isfile(pathname):
                dest_path_in_zip = os.path.join(CodeChecker.target_name_in_zip, dirname, os.path.basename(pathname))
                add_file_to_zip(output_zip_path, pathname, dest_path_in_zip)
                config_checking_print(f"add code {dirname} {pathname} to zip")

    @staticmethod
    def compare(bench_dir, cmp_dir, output_path):
        bench_code_dir = os.path.join(bench_dir, CodeChecker.target_name_in_zip)
        cmp_code_dir = os.path.join(cmp_dir, CodeChecker.target_name_in_zip)
        code_output_dir = os.path.join(output_path, CodeChecker.result_dirname)
        compare_directories(bench_code_dir, cmp_code_dir, code_output_dir)
        filepaths = get_all_files(output_path)
        code_output_filepath = os.path.join(output_path, CodeChecker.result_filename)
        write_list_to_file(file_suffix_to_label(filepaths), code_output_filepath)