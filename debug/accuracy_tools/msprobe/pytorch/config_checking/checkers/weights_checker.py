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
import subprocess
import re
import zlib
import json
import torch

from msprobe.pytorch.config_checking.checkers.base_checker import BaseChecker
from msprobe.pytorch.config_checking.utils.packing import create_file_in_zip
from msprobe.pytorch.config_checking.utils.utils import load_yaml, merge_keys, write_content_to_file, load_json
from msprobe.pytorch.config_checking.config_checker import register_checker_item, register_pre_forward_fun_list
from msprobe.pytorch.config_checking.utils.utils import (config_checking_print, get_rank, get_tensor_features,
                                         read_rank_result_to_dict, compare_dicts, write_list_to_file,
                                         write_content_to_file)


def collect_weights_data(model):
    weights_data = {}
    for name, param in model.named_parameters():
        if param.dtype == torch.bfloat16:
            param = param.float()
        data_bytes = param.cpu().detach().numpy().tobytes()
        hash_value = zlib.crc32(data_bytes)
        weights_data[name] = get_tensor_features(param)
    return weights_data


def compare_weights_data(npu_path, bench_path):
    npu_data = load_json(npu_path)
    bench_data = load_json(bench_path)
    key_list = merge_keys(npu_data, bench_data)
    result = "The weights of blow tensor is not same:\n"
    for tensor_name in key_list:
        if npu_data.get(tensor_name) != bench_data.get(tensor_name):
            result += f"{tensor_name}\n"
    return result


@register_checker_item("weights")
class WeightsChecker(BaseChecker):
    input_needed = "model"
    multi_rank = True

    target_name_in_zip = "weights"
    result_filename = "weights_data_check_result.txt"

    @staticmethod
    def pack(pack_input):
        output_zip_path = pack_input.output_zip_path

        def collect_weights(model, data_input):
            weights_data_dict = collect_weights_data(model)
            weights_data_filepath = os.path.join(WeightsChecker.target_name_in_zip, f"rank{get_rank()}.json")
            create_file_in_zip(output_zip_path, weights_data_filepath, json.dumps(weights_data_dict, indent=4))
            config_checking_print(f"add weights info to zip")
        register_pre_forward_fun_list(collect_weights)

    @staticmethod
    def compare(bench_dir, cmp_dir, output_path):
        bench_weight_pack_path = os.path.join(bench_dir, WeightsChecker.target_name_in_zip)
        cmp_weight_pack_path = os.path.join(cmp_dir, WeightsChecker.target_name_in_zip)
        bench_weight = read_rank_result_to_dict(bench_weight_pack_path)
        cmp_weight = read_rank_result_to_dict(cmp_weight_pack_path)
        deleted, added, changed, result = compare_dicts(bench_weight, cmp_weight)
        output_filepath = os.path.join(output_path, WeightsChecker.result_filename)
        write_content_to_file(json.dumps(result, indent=4), output_filepath)    
