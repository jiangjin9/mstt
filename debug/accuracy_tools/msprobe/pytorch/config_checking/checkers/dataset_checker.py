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
import hashlib
import torch
from msprobe.core.common.file_utils import create_file_with_content, create_file_in_zip
from msprobe.pytorch.common.utils import get_rank_id
from msprobe.pytorch.config_checking.checkers.base_checker import BaseChecker
from msprobe.pytorch.config_checking.config_checker import register_checker_item, register_pre_forward_fun_list
from msprobe.pytorch.config_checking.utils.utils import config_checking_print, \
    read_rank_result_to_dict, compare_dicts  
from msprobe.core.common.decorator import recursion_depth_decorator


def hash_object(obj):
    hash_obj = hashlib.sha256()
    hash_obj.update(str(sorted(obj)).encode('utf-8'))
    return hash_obj.hexdigest()


def process_tensor(tensor):
    return {
        'max': float(tensor.max().item()),
        'min': float(tensor.min().item()),
        'mean': float(tensor.mean().item()),
        'norm': float(torch.norm(tensor).item())
    }


@recursion_depth_decorator("config_check: process_obj")
def process_obj(obj):
    if isinstance(obj, torch.Tensor):
        return process_tensor(obj)
    elif isinstance(obj, (tuple, list)):
        return {i: process_obj(x) for i, x in enumerate(obj)}
    elif isinstance(obj, dict):
        return {k: process_obj(v) for k, v in obj.items()}
    else:
        return hash_object(obj)


def parse_args_and_kargs(args, kwargs):
    processed_args = process_obj(args)
    processed_kargs = process_obj(kwargs)

    return {
        'args': processed_args,
        'kwargs': processed_kargs
    }


@register_checker_item("dataset")
class DatasetChecker(BaseChecker):
    input_needed = "model"
    multi_rank = True

    target_name_in_zip = "dataset"
    result_filename = "dataset_check_result.txt"

    @staticmethod
    def pack(pack_input):
        output_zip_path = pack_input.output_zip_path

        def collect_input(model, args, kwargs):
            features = parse_args_and_kargs(args, kwargs)
            dataset_filepath = os.path.join(DatasetChecker.target_name_in_zip, f"rank{get_rank_id()}.json")
            create_file_in_zip(output_zip_path, dataset_filepath, json.dumps(features, indent=4))
            config_checking_print(f"add first dataset input features to zip")
            
        register_pre_forward_fun_list(collect_input)

    @staticmethod
    def compare(bench_dir, cmp_dir, output_path):
        bench_dataset_pack_path = os.path.join(bench_dir, DatasetChecker.target_name_in_zip)
        cmp_dataset_pack_path = os.path.join(cmp_dir, DatasetChecker.target_name_in_zip)
        bench_dataset = read_rank_result_to_dict(bench_dataset_pack_path)
        cmp_dataset = read_rank_result_to_dict(cmp_dataset_pack_path)
        deleted, added, changed, result = compare_dicts(bench_dataset, cmp_dataset)
        output_filepath = os.path.join(output_path, DatasetChecker.result_filename)
        create_file_with_content(json.dumps(result, indent=4), output_filepath)        
