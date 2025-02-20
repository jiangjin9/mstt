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

import json
import os

import torch

from msprobe.pytorch.config_checking.checkers.base_checker import BaseChecker
from msprobe.pytorch.config_checking.config_checker import register_checker_item
from msprobe.pytorch.config_checking.utils.hash import bytes_hash
from msprobe.pytorch.config_checking.utils.packing import create_file_in_zip
from msprobe.pytorch.config_checking.utils.utils import config_checking_print
from msprobe.pytorch.config_checking.utils.utils import load_json, compare_dict, write_list_to_file


def tensor_to_hash(tensor):
    tensor_bytes = tensor.cpu().numpy().tobytes()
    return bytes_hash(tensor_bytes)


def tensor_in_state_dict_to_hash(state_dict):
    result = {}
    for key, value in state_dict.items():
        result[key] = tensor_to_hash(value)
    return result


def load_ckpt_file_in_zip(dirpath):
    ckpt_filepath = os.path.join(dirpath, CheckpointChecker.target_name_in_zip)
    ckpt_dict = load_json(ckpt_filepath)
    return ckpt_dict


@register_checker_item("ckpt")
class CheckpointChecker(BaseChecker):
    input_needed = "ckpt_path"

    target_name_in_zip = "ckpt_data.txt"
    result_filename = "ckpt_data_check_result.txt"

    @staticmethod
    def pack(pack_input):
        output_zip_path = pack_input.output_zip_path
        ckpt_data = torch.load(pack_input.ckpt_path)
        if not isinstance(ckpt_data, dict):
            raise Exception(f"{pack_input.ckpt_path} is not state dict")
        result = tensor_in_state_dict_to_hash(ckpt_data)
        create_file_in_zip(output_zip_path, CheckpointChecker.target_name_in_zip, json.dumps(result, indent=4))
        config_checking_print(f"add ckpt info to zip")

    @staticmethod
    def compare(bench_dir, cmp_dir, output_path):
        bench_ckpt_data = load_ckpt_file_in_zip(bench_dir)
        cmp_ckpt_data = load_ckpt_file_in_zip(cmp_dir)
        result = compare_dict(bench_ckpt_data, cmp_ckpt_data)
        output_filepath = os.path.join(output_path, CheckpointChecker.result_filename)
        write_list_to_file(result, output_filepath)
        
