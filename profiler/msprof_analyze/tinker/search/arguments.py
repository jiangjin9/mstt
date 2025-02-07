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

import argparse
import os
from argparse import Namespace
from datetime import datetime, timezone, timedelta
from typing import Union

from tinker.utils.logger import LOGGER
from tinker.utils.utils import project_root


model_infos = {
    # model info 示例： model_size: (num_layers, encoder_seq_length, hidden_size, ffn_hidden_size, num_attention_heads, kv_channels, vocab_size, params_dtype)
    "qwen15": {
        "14b": [40],
        "4b": [40],
        "7b": [32],
        "32b": [64],
        "72b": [80],
    },
    "baichuan2": {"13b": [40]},
    "gpt": {
        "350M": (24, 2048, 1024, 1024 * 4, 16, 1024 // 16, 51200, "fp16"),
        "1_3b": (24, 2048, 2048, 2048 * 4, 16, 2048 // 16, 51200, "fp16"),
        "2_6b": (32, 2048, 2560, 2560 * 4, 32, 2560 // 32, 51200, "fp16"),
        "6_7b": (32, 2048, 4096, 4096 * 4, 32, 4096 // 32, 51200, "fp16"),
        "13b": (40, 2048, 5120, 5120 * 4, 40, 5120 // 40, 51200, "fp16"),
        "65b": (80, 2048, 8192, 8192 * 4, 64, 8192 // 64, 51200, "fp16"),
        "scale-layer": (1, 2048, 512, 512 * 4, 8, 512 // 8, 51200, "fp16")
    },
    "llama2": {
        "7b": (32, 2048, 4096, 11008, 32, 11008 // 32, 51200, "fp16"),
        "13b": [40],
        "34b": (48, 4096, 8192, 22016, 64, 22016 // 64, 51200, "fp16"),
        "70b": [80],
    },
    "llama3": {"8b": [32]},
    "aquila": {
        "6b": (32, 2048, 4096, 11008, 32, 128, 51200, "fp16")
    },
    "codellama": {
        "34b": (48, 4096, 8192, 22016, 64, 22016 // 64, 51200, "fp16")
    },
    "mixtral": {
        "7x8b": (32, None, None, None, None, None, None, None)
    },
    "bloom": {
        "7b": (30, 2048, 4096, 4096 * 4, 32, 4096 // 32, 51200, "fp16")
    },
    "chatglm3": {
        "6b": (28, 8192, 4096, 13696, 32, 4096 // 32, 51200, "fp16")
    },
    "t5": {
        # 220M的情况 "220M": (12, SEQ_LEN, DECODER_SEQ_LEN, 768, 3072, 12, 64, 30592, "fp16"),
        "770M": (24, 2048, 512, 1024, 4096, 16, 64, 30592, "fp16"),
        "3b": (24, 2048, 512, 1024, 16384, 32, 128, 30592, "fp16"),
        "6b": (24, 2048, 512, 1024, 32768, 64, 128, 30592, "fp16"),
        "11b": (24, 2048, 512, 1024, 65536, 128, 128, 30592, "fp16"),
        "22b": (48, 2048, 512, 1024, 65536, 128, 128, 30592, "fp16"),
    },
}


def print_args(args):
    """Print arguments."""
    LOGGER.info('------------------------ arguments ------------------------')
    str_list = []
    for arg in vars(args):
        dots = '.' * (48 - len(arg))
        str_list.append('  {} {} {}'.format(arg, dots, getattr(args, arg)))
    for arg in sorted(str_list, key=lambda x: x.lower()):
        LOGGER.info(arg)
    LOGGER.info('-------------------- end of arguments ---------------------')


def preprocess_args(args: argparse.Namespace):
    args.num_npus = args.num_npus_per_node * args.num_nodes

    if args.num_layers is None:
        args.num_layers = model_infos.get(args.model_name, {}).get(args.model_size, [1])[0]

    # 当前固定值
    args.memory_main_params = 2
    args.memory_optimizer = 4

    formatted_time = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d-%H-%M-%S')
    mission_id = (
        f"{args.model_name}-{args.model_size}-gbs{args.global_batch_size}-{args.memory_limit}-{args.num_nodes}"
        f"nodes{args.num_npus_per_node}npus-{formatted_time}")
    args.profiled_data_path = args.profiled_data_path.replace("\\", "/")
    if '/' not in args.profiled_data_path:
        # 文件夹路径入参不含'/'路径分隔符，则认为该文件夹在profiled_data中
        project_dir = project_root()
        args.profiled_data_path = os.path.join(project_dir, 'profiled_data', args.profiled_data_path)

    if args.output_dir is None:
        # 没有输入 output_dir，就用在项目路径下进行
        project_dir = project_root()
        args.log_path = os.path.join(project_dir, 'results', mission_id)
        args.config_save_path = os.path.join(args.log_path, 'configs')
        args.log_file = os.path.join(args.log_path, f'{mission_id}.log')
    else:
        # 输入就在 output_dir 下新建results文件夹
        args.log_path = os.path.join(args.output_dir, 'results', mission_id)
        args.config_save_path = os.path.join(args.log_path, 'configs')
        args.log_file = os.path.join(args.log_path, f'{mission_id}.log')

    return args
