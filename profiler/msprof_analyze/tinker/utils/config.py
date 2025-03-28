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


import os
import argparse
from typing import List

from tinker.utils.utils import extract_arg_value_from_json, extract_arg_names_from_json, \
    check_path_exist, check_path_before_create, check_files_in_dir, check_file_suffix, project_root

TINKER_DIR = os.path.join(project_root(), 'tinker')
CONFIG_PATH = os.path.join(TINKER_DIR, 'parameter_config.json')
test_free_args = ['prof_tp', 'prof_sp', 'pretrain_script_path_search']


def add_args(parser: argparse.ArgumentParser):
    """定义人工指定参数的函数"""
    # 性能测量(感知器)参数
    add_profile_args(parser)

    # 仿真器参数
    add_simulate_args(parser)

    # 策略寻优参数(优化器)参数, 不包含仿真器参数
    add_search_args(parser)

    return parser


def add_search_args(parser: argparse.ArgumentParser):
    """添加策略寻优参数(优化器)参数, 不包含仿真器参数中的重复项"""
    search_group = parser.add_argument_group(title='search group')
    search_group.add_argument('-cpus', '--cpus', type=int,
                        help='number of cpu, search process will be faster if larger')
    search_group.add_argument('-mem', '--memory_limit', type=int, help='memory limit')
    search_group.add_argument('-output', '--output_dir', type=str, default=None,
                        help='path to save results for optimizer-search, log file etc.')
    search_group.add_argument('-shs', '--pretrain_script_path_search', type=str,
                        help='path to pretrain shell script need to be optimized (defaults to profile phase\'s)')


def add_simulate_args(parser: argparse.ArgumentParser):
    """添加仿真器参数"""
    simulate_group = parser.add_argument_group(title='simulate group')
    simulate_group.add_argument('-gbs', '--global_batch_size', type=int,
                        help='global batch size, required')
    simulate_group.add_argument('-nodes', '--num_nodes', type=int,
                        help='number of nodes, required')
    simulate_group.add_argument('-n', '--num_npus_per_node', type=int,
                        help='number of npus on single node, required')
    simulate_group.add_argument('-profiled', '--profiled_data_path', type=str,
                        help='path of profiled data, required')
    simulate_group.add_argument('--simu_tp', type=int, help='tensor parallel')
    simulate_group.add_argument('--simu_pp', type=int, help='pipeline parallel')
    simulate_group.add_argument('--simu_ep', type=int, help='expert parallel')
    simulate_group.add_argument('--simu_sp', type=int, help='sequence parallel')
    simulate_group.add_argument('--zero', type=int, help='mode of zero', choices=[0, 1])
    simulate_group.add_argument('-mbs', '--micro_batch_size', type=int, help='micro batch size')
    simulate_group.add_argument('--num_layer_list', type=str,
                        help='a list of number of layers, seperated by comma; e.g., 4,4,4,4, required')
    simulate_group.add_argument('--recompute', type=int, help='enable full recompute', choices=[0, 1])
    simulate_group.add_argument('-d', '--detail', action='store_true',
                        help='show detailed memory construct')


def add_profile_args(parser: argparse.ArgumentParser):
    """添加性能测量(感知器)参数"""
    profile_group = parser.add_argument_group(title='profile information')
    profile_group.add_argument('-name', '--model_name', type=str, help='model name')
    profile_group.add_argument('-size', '--model_size', type=str, help='model size')
    profile_group.add_argument('-sh', '--pretrain_script_path', type=str, help='pretrain shell script')
    profile_group.add_argument('-v', '--version', type=str, help='version for modellink')
    profile_group.add_argument('-tp', '--prof_tp', type=str,
                        help='specify the TP-value for profiling, default for all TP')
    profile_group.add_argument('-sp', '--prof_sp', type=str,
                        help='specify the SP-value for profiling, default for all SP')
    profile_group.add_argument('--max_mbs', type=int, help='specify the max mbs for profiling, default: 65536')
    profile_group.add_argument('-p', '--save_path', type=str,
                        help='directory to save profied data, default:`./profiled_data`')
    profile_group.add_argument('-i', '--task_id', type=str, help='specify suffix of profiled data dir')
    profile_group.add_argument('--max_npu', type=int, help='specify the max npu-nums, default: 8')


def parse_args() -> argparse.Namespace:
    """接收命令行参数"""
    # 创建ArgumentParser 对象
    description = 'parse args for tinker auto parallel'
    parser = argparse.ArgumentParser(description=description)

    # 定义位置参数
    parser.add_argument('-m', '--mode', type=str, default='all', choices=['all', 'profile', 'search', 'simulate'],
                        help='tinker mode, default value is all')
    parser.add_argument('-config', '--config_path', type=str, default=CONFIG_PATH,
                        help='path of parameter_config.json')
    # 接收人工指定的参数
    parser = add_args(parser)

    # 解析命令行参数
    args = parser.parse_args()
    return args


def process_path(args):
    if args.mode == 'search':
        args.profiled_data_path = args.profiled_data_path.replace("\\", "/")
        if '/' not in args.profiled_data_path:
            # 文件夹路径入参不含'/'路径分隔符，则认为该文件夹在profiled_data中
            project_dir = project_root()
            args.profiled_data_path = os.path.join(project_dir, 'profiled_data', args.profiled_data_path)


def check_args(args: argparse.Namespace) -> argparse.Namespace:
    """参数校验"""

    # 检验参数列表各项是否为None
    def check_args_none(arg_list: List[str]):
        for arg in arg_list:
            check_arg_none(arg)
        if error_args:
            raise Exception(
                f'arguments {error_args} are required for mode {args.mode}, '
                f'please specify the {error_args}.'
            )

    # 检验参数是否为None
    def check_arg_none(arg: str):
        """检查参数是否为None, 并根据配置文件设置默认值或记录错误"""
        default_value = extract_arg_value_from_json(args.mode, arg, args.config_path)
        if args.mode == 'all':
            test_free_args.append('profiled_data_path')
        if args.mode != 'profile':
            test_free_args.append('pretrain_script_path')
        if getattr(args, arg) is None and default_value is None and \
                arg not in test_free_args:
            # 既未指定参数, 也未在配置文件中设置有效值
            error_args.append(arg)
        elif getattr(args, arg) is None:
            # 未指定参数, 采用配置文件json中的默认值
            setattr(args, arg, default_value)

    # 检验路径参数是否有效
    def check_path_valid(mode: str):
        """检查路径参数是否有效"""
        if args.mode == 'profile':
            check_path_exist(args.pretrain_script_path)
            check_file_suffix(args.pretrain_script_path, 'sh')
            check_path_before_create(args.save_path)
        elif args.mode == 'simulate':
            check_path_exist(args.profiled_data_path)
            check_files_in_dir(args.profiled_data_path)
        elif args.mode == 'search':
            check_path_exist(args.profiled_data_path)
            check_files_in_dir(args.profiled_data_path)
            check_path_before_create(args.output_dir)
        else:
            check_path_exist(args.pretrain_script_path)
            check_file_suffix(args.pretrain_script_path, 'sh')
            check_path_before_create(args.save_path)
            check_path_before_create(args.output_dir)

    error_args = []
    arg_list = extract_arg_names_from_json(args.mode, args.config_path)
    check_args_none(arg_list)
    process_path(args)
    check_path_valid(args.mode)

    return args