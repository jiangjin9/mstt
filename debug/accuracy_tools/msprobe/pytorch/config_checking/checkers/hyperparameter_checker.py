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
import json
import re
import tempfile
from difflib import SequenceMatcher

from typing import Union, List, Dict, Any

from msprobe.pytorch.config_checking.checkers.base_checker import BaseChecker
from msprobe.pytorch.config_checking.config_checker import register_checker_item
from msprobe.pytorch.config_checking.utils.utils import compare_dict, config_checking_print
from msprobe.core.common.file_utils import (os_walk_for_files, create_file_in_zip, load_json, create_file_with_list,
                                            FileOpen)
from msprobe.core.common.const import FileCheckConst, Const


@register_checker_item("hyperparameter")
class HyperparameterChecker(BaseChecker):
    input_needed = "shell_path"
    target_name_in_zip = "hyperparameters"
    result_filename = "hyperparameter_diff.txt"

    PARAMETER_NAME_MAPPING = {
        "learning_rate": ["lr", "learningrate"],
        "batch_size": ["batch", "bs", "batch_size_per_gpu"],
        "epochs": ["num_epochs", "max_epochs", "epoch"],
        "weight_decay": ["wd", "weightdecay"],
        "dropout_rate": ["dropout", "drop_rate"],
    }

    @staticmethod
    def pack(pack_input):
        shell_path = pack_input.shell_path
        output_zip_path = pack_input.output_zip_path

        if not isinstance(shell_path, list):
            raise TypeError("shell_path should be a list of file paths.")

        for index, script_path in enumerate(shell_path):
            if os.path.isfile(script_path):
                hyperparameters = HyperparameterChecker._extract_hyperparameters_from_script(script_path)
                if hyperparameters:
                    create_file_in_zip(output_zip_path, os.path.join(HyperparameterChecker.target_name_in_zip,
                                                                     HyperparameterChecker.target_name_in_zip +
                                                                     Const.REPLACEMENT_CHARACTER + str(index)
                                                                     + FileCheckConst.JSON_SUFFIX),
                                       json.dumps(hyperparameters, indent=4))
                    config_checking_print(f"add hyperparameters args to zip")
                else:
                    config_checking_print(f"Warning: Failed to extract hyperparameters from script {script_path}")
            else:
                config_checking_print(f"Warning: Script path {script_path} is not a file.")

    @staticmethod
    def compare(bench_dir, cmp_dir, output_path):
        bench_model_dir = os.path.join(bench_dir, HyperparameterChecker.target_name_in_zip)
        cmp_model_dir = os.path.join(cmp_dir, HyperparameterChecker.target_name_in_zip)
        output_filepath = os.path.join(output_path, HyperparameterChecker.result_filename)
        bench_hyperparameters = HyperparameterChecker.load_hyperparameters(bench_model_dir)
        cmp_hyperparameters = HyperparameterChecker.load_hyperparameters(cmp_model_dir)

        if len(bench_hyperparameters) != len(cmp_hyperparameters):
            config_checking_print("The shell path length dose not match!")
            raise Exception("The shell path length dose not match!")

        all_diffs = []
        all_files = set(bench_hyperparameters.keys()) | set(cmp_hyperparameters.keys())

        for filename in all_files:
            bench_params = bench_hyperparameters.get(filename, {})
            cmp_params = cmp_hyperparameters.get(filename, {})

            if bench_params and cmp_params:
                all_diffs.extend(HyperparameterChecker.compare_param(bench_params, cmp_params, filename))

            elif bench_params is not None:
                all_diffs.append(f"[Only in benchmark] File: {filename}")
            else:
                all_diffs.append(f"[Only in compare] File: {filename}")
        create_file_with_list(all_diffs, output_filepath)

    @staticmethod
    def compare_param(bench_params, cmp_params, filename):
        all_diffs = []
        file_diffs = []
        bench_param_names = bench_params.keys()
        for bench_param_name in bench_param_names:
            matched_cmp_param_name = HyperparameterChecker._fuzzy_match_parameter(bench_param_name, cmp_params)
            if matched_cmp_param_name:
                bench_param_value = bench_params[bench_param_name]
                cmp_param_value = cmp_params[matched_cmp_param_name]
                if bench_param_value != cmp_param_value:
                    diff = compare_dict({bench_param_name: bench_param_value},
                                        {matched_cmp_param_name: cmp_param_value})
                    if diff:
                        file_diffs.extend(
                            [f"  Parameter '{bench_param_name}' (matched with '{matched_cmp_param_name}'): {d}"
                             for d in diff])
                del cmp_params[matched_cmp_param_name]
            else:
                file_diffs.append(
                    f"  [Only in benchmark] Parameter: '{bench_param_name}': {bench_params[bench_param_name]}")
        for cmp_param_name, cmp_param_value in cmp_params.items():
            file_diffs.append(f"  [Only in compare] Parameter: '{cmp_param_name}': {cmp_param_value}")
        if file_diffs:
            file_diffs.sort()
            all_diffs.append(f"File: {filename}")
            all_diffs.extend(file_diffs)
        return all_diffs

    @staticmethod
    def load_hyperparameters(model_dir):
        hyperparameters = {}
        if not os.path.exists(model_dir):
            return hyperparameters
        subfiles = os_walk_for_files(model_dir, Const.MAX_TRAVERSAL_DEPTH)
        for files in subfiles:
            if files["file"].endswith(FileCheckConst.JSON_SUFFIX):
                filepath = os.path.join(files["root"], files["file"])
                relative_filepath = os.path.relpath(filepath, model_dir)
                params = load_json(filepath)
                if params:
                    hyperparameters[relative_filepath] = params
        return hyperparameters

    @staticmethod
    def _extract_hyperparameters_from_script(script_path: str) -> Dict[str, Any]:
        """
        Extracts arguments from bash script used to run a model training.
        """
        hyperparameters = {}
        script_content_list = []
        with FileOpen(script_path, 'r') as file:
            for line in file:
                stripped_line = line.lstrip()
                if not stripped_line.startswith('#'):
                    line = line.split('#')[0].rstrip() + '\n'
                    if line.strip():
                        script_content_list.append(line)
        script_content = ''.join(script_content_list)

        command_line = re.search(r'torchrun\s[^|]*|python -m torch.distributed.launch\s[^|]*', script_content,
                                 re.DOTALL)
        if command_line:
            command_line = command_line.group()

            blocks = re.findall(r'([a-zA-Z0-9_]{1,20}_ARGS)="(.*?)"', script_content, re.DOTALL)
            block_contents = {}
            for block_name, block_content in blocks:
                block_content = block_content.replace('\n', ' ')
                block_contents[block_name] = block_content
                command_line = command_line.replace(f"${block_name}", block_content)

            matches = re.findall(r'--([\w-]+)(?:\s+([^\s\\]+))?', command_line)
            for match in matches:
                key, value = match
                args_key = re.match(r'\$\{?(\w+)}?', value)
                if args_key:
                    env_vars = re.findall(rf'{args_key.group(1)}=\s*(.+)', script_content)
                    if env_vars:
                        value = env_vars[-1]
                hyperparameters[key] = value if value else True

        return hyperparameters

    @staticmethod
    def _fuzzy_match_parameter(param_name: str, available_params: Dict[str, Any]) -> Union[str, None]:
        """
        Fuzzy matches a parameter name against available parameter names using predefined
        mappings and string similarity.
        """
        if param_name in available_params:
            return param_name

        canonical_name = None
        for standard_name, aliases in HyperparameterChecker.PARAMETER_NAME_MAPPING.items():
            if param_name == standard_name or param_name in aliases:
                canonical_name = standard_name
                break

        if canonical_name:
            if canonical_name in available_params:
                return canonical_name
            for alias in HyperparameterChecker.PARAMETER_NAME_MAPPING[canonical_name]:
                if alias in available_params:
                    config_checking_print(
                        f"Matched '{param_name}' to alias '{alias}' via canonical name '{canonical_name}'")
                    return alias

        best_match_name = None
        best_match_ratio = 0.8
        for available_param_name in available_params:
            ratio = SequenceMatcher(None, param_name.lower(), available_param_name.lower()).ratio()
            if ratio > best_match_ratio:
                best_match_ratio = ratio
                best_match_name = available_param_name

        if best_match_name:
            config_checking_print(
                f"Fuzzy matched parameter '{param_name}' to '{best_match_name}' (similarity: {best_match_ratio:.2f})")
            return best_match_name

        return None
