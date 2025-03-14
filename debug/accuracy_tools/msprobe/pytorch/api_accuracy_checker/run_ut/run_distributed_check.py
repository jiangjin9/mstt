# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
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
import sys
import time
from collections import namedtuple
import copy

import torch_npu
import torch.distributed as dist
import torch.multiprocessing as mp

from msprobe.core.common.const import Const, FileCheckConst, DistributedCheckConst, CompareConst
from msprobe.core.common.file_utils import FileChecker, write_csv, create_directory
from msprobe.core.compare.utils import check_and_return_dir_contents
from msprobe.pytorch.api_accuracy_checker.common.config import CheckerConfig
from msprobe.pytorch.api_accuracy_checker.common.utils import extract_basic_api_segments
from msprobe.pytorch.api_accuracy_checker.run_ut.run_ut_utils import generate_device_params, get_group_info, \
    is_port_in_use
from msprobe.pytorch.api_accuracy_checker.run_ut.run_ut import get_api_info
from msprobe.pytorch.api_accuracy_checker.run_ut.distributed_function_registry import distributed_func_registry
from msprobe.pytorch.common.log import logger
from msprobe.pytorch.common.parse_json import parse_json_info_forward_backward
from msprobe.pytorch.hook_module.api_register import get_api_register
from msprobe.pytorch.pt_config import parse_json_config


api_register = get_api_register(return_new=True)
api_register.initialize_hook(None)
distribute_api_key = Const.PT_FRAMEWORK + Const.SEP + Const.PT_API_TYPE_DIST
distributed_func = api_register.ori_api_attr.get(distribute_api_key, {})

os.environ['HCCL_DETERMINISTIC'] = str(True)
current_time = time.strftime("%Y%m%d%H%M%S")
RESULT_FILE_NAME = "accuracy_checking_result_" + current_time + ".csv"
RESULT_CSV_HEADER = [['API_NAME', 'RANK', 'COMPARE_RESULT', 'MESSAGE']]
DistributedCheckParams = namedtuple("DistributedCheckParams", ["api_full_name", "all_args", "all_kwargs", 
                                                                "group_ranks", "result_file_path", "checker_config"])
special_rank_api_list = [DistributedCheckConst.SCATTER, 
                         DistributedCheckConst.ALL_TO_ALL, 
                         DistributedCheckConst.ALL_TO_ALL_SINGLE]


def cleanup():
    dist.destroy_process_group()


def distributed_setup(rank, world_size, master_ip, master_port):
    init_method = DistributedCheckConst.TCP + Const.COLON + Const.DOUBLE_SLASH + master_ip + Const.COLON + master_port
    dist.init_process_group(backend=DistributedCheckConst.HCCL, init_method=init_method,
                            world_size=world_size, rank=rank)


def parse_distributed_api(forward_content):
    distributed_api = {}
    for api_full_name, api_info_dict in forward_content.items():
        split_name = api_full_name.split(Const.SEP)[0]
        if split_name == Const.DISTRIBUTED:
            distributed_api.update({api_full_name: api_info_dict})
    return distributed_api


def _run_distributed_parser(parser):
    parser.add_argument("-api_info", "--api_info_dir", dest="api_info_dir", default="", type=str,
                        help="<Required> The api param tool result dir: generate from api param tool. ",
                        required=True)
    parser.add_argument("-o", "--out_path", dest="out_path", default="", type=str,
                        help="<optional> The ut task result out path.",
                        required=False)
    parser.add_argument("-config", "--config_path", dest="config_path", default="", type=str,
                        help="<optional> The path of config.json", required=False)


def _run_distributed(parser=None):
    if parser is None:
        parser = argparse.ArgumentParser()
    _run_distributed_parser(parser)
    args = parser.parse_args(sys.argv[1:])
    run_distributed_command(args)


def run_distributed_command(args):
    input_checker = FileChecker(args.api_info_dir, FileCheckConst.DIR, ability=FileCheckConst.READ_ABLE)
    api_info_dir = input_checker.common_check()
    ranks = sorted(check_and_return_dir_contents(api_info_dir, Const.RANK))
    file_paths = [os.path.join(api_info_dir, rank, 'dump.json') for rank in ranks]
    forward_contents = []
    real_data_paths = []
    for file_path in file_paths:
        forward_content, _, real_data_path = parse_json_info_forward_backward(file_path)
        if real_data_path:
            dump_path = os.path.dirname(file_path)
            real_data_path = os.path.join(dump_path, Const.DUMP_TENSOR_DATA)
        distributed_api = parse_distributed_api(forward_content)
        forward_contents.append(distributed_api)
        real_data_paths.append(real_data_path)
    
    out_path = args.out_path if args.out_path else Const.DEFAULT_PATH
    create_directory(out_path)
    out_path_checker = FileChecker(out_path, FileCheckConst.DIR, ability=FileCheckConst.WRITE_ABLE)
    out_path = out_path_checker.common_check()
    result_file_path = os.path.join(out_path, RESULT_FILE_NAME)
    write_csv(RESULT_CSV_HEADER, result_file_path)
    if args.config_path:
        config_path_checker = FileChecker(args.config_path, FileCheckConst.FILE, 
                                          FileCheckConst.READ_ABLE, FileCheckConst.JSON_SUFFIX)
        checked_config_path = config_path_checker.common_check()
        _, task_config = parse_json_config(checked_config_path, Const.RUN_UT)
        checker_config = CheckerConfig(task_config)
    else:
        checker_config = CheckerConfig()
    run_distributed_check(forward_contents, real_data_paths, result_file_path, checker_config)


def run_distributed_check(forward_contents, real_data_paths, result_file_path, checker_config):
    for rank, forward_content in enumerate(forward_contents):
        logger.info("Start to check distributed api in rank {}.".format(rank))
        
        for api_full_name, api_info_dict in forward_content.items():
            _, api_name = extract_basic_api_segments(api_full_name)
            
            if api_name not in distributed_func_registry.support_api_list:
                message = "The api {} doesn't support distributed check.".format(api_full_name)
                logger.warning(message)
                result_rows = []
                df_row = list([api_full_name, rank, CompareConst.SKIP, message])
                result_rows.append(df_row)
                write_csv(result_rows, result_file_path)
                continue

            if api_info_dict.get('used'):
                continue
            
            group_ranks, group_id = get_group_info(api_full_name, api_name, api_info_dict)
            if not group_ranks or not group_id:
                logger.warning("The api {} doesn't support distributed check.".format(api_full_name))
                continue
            all_args, all_kwargs = get_distributed_args_kwargs(forward_contents, api_full_name, 
                                                               real_data_paths, group_ranks)
            try:
                distributed_check_params = DistributedCheckParams(api_full_name, all_args, all_kwargs, group_ranks,
                                                                  result_file_path, checker_config)
                distributed_check(distributed_check_params)
            except Exception as e:
                logger.error("The api {} in rank {} distributed check failed.".format(api_full_name, rank))
                result_rows = []
                df_row = list([api_full_name, rank, CompareConst.ERROR, str(e)])
                result_rows.append(df_row)
                write_csv(result_rows, result_file_path)


def distributed_check(distributed_check_params):
    api_full_name = distributed_check_params.api_full_name
    all_args = distributed_check_params.all_args
    all_kwargs = distributed_check_params.all_kwargs
    group_ranks = distributed_check_params.group_ranks
    result_file_path = distributed_check_params.result_file_path
    checker_config = distributed_check_params.checker_config

    _, api_name = extract_basic_api_segments(api_full_name)
    nprocs = len(group_ranks)
    distributed_config = {}
    distributed_config[DistributedCheckConst.API_FULL_NAME] = api_full_name
    distributed_config[DistributedCheckConst.API_NAME] = api_name
    distributed_config[DistributedCheckConst.GROUP_RANKS] = group_ranks
    distributed_config[DistributedCheckConst.ALL_ARGS] = all_args
    distributed_config[DistributedCheckConst.ALL_KWARGS] = all_kwargs
    distributed_config[DistributedCheckConst.RESULT_FILE_PATH] = result_file_path
    benchmark_function = distributed_func_registry.get_bench_function(api_name)
    distributed_config[DistributedCheckConst.BENCHMARK_RESULT] = benchmark_function(api_name, all_args, all_kwargs)
    distributed_config[DistributedCheckConst.MASTER_IP] = checker_config.master_ip
    distributed_config[DistributedCheckConst.MASTER_PORT] = checker_config.master_port
    distributed_config[DistributedCheckConst.WORLD_SIZE] = nprocs
    
    if is_port_in_use(checker_config.master_port, checker_config.master_ip):
        raise ValueError(
            f"Warning: Port {checker_config.master_port} on host "
            f"{checker_config.master_ip} is already in use."
        )
    logger.info(f"Port {checker_config.master_port} on host {checker_config.master_ip} is available.")

    mp.spawn(run_hccl,
             args=(distributed_config,),
             nprocs=nprocs)


def run_hccl(rank, distributed_config):
    local_rank = distributed_config[DistributedCheckConst.GROUP_RANKS][rank]
    torch_npu.npu.set_device(local_rank)
    world_size = distributed_config[DistributedCheckConst.WORLD_SIZE]
    master_ip = distributed_config[DistributedCheckConst.MASTER_IP]
    master_port = distributed_config[DistributedCheckConst.MASTER_PORT]
    distributed_setup(rank, world_size, master_ip, master_port)
    api_full_name = distributed_config[DistributedCheckConst.API_FULL_NAME]
    api_name = distributed_config[DistributedCheckConst.API_NAME]
    rank_args = distributed_config[DistributedCheckConst.ALL_ARGS][rank]
    rank_kwargs = distributed_config[DistributedCheckConst.ALL_KWARGS][rank]
    result_file_path = distributed_config[DistributedCheckConst.RESULT_FILE_PATH]
    benchmark_result = distributed_config[DistributedCheckConst.BENCHMARK_RESULT]
    device_args, _ = generate_device_params(rank_args, rank_kwargs, False, api_name)
    origin_args = copy.copy(device_args)
    logger.info("Start to check distributed api {} in rank {}.".format(api_full_name, local_rank))
    distributed_func.get(api_name)(*device_args)
    dist.barrier()
    if api_name in special_rank_api_list:
        local_rank = rank
    kwargs = {
        "local_rank": local_rank,
        "origin_args": origin_args
    }
    compare_function = distributed_func_registry.get_compare_function(api_name)
    status = compare_function(device_args, benchmark_result, **kwargs)
    message = ''
    result_rows = []
    df_row = list([api_full_name, local_rank, status, message])
    result_rows.append(df_row)
    write_csv(result_rows, result_file_path)
    cleanup()


def get_distributed_args_kwargs(forward_contents, api_full_name, real_data_paths, group_ranks):
    all_args, all_kwargs = [], []
    _, api_name = extract_basic_api_segments(api_full_name)
    for group_rank in group_ranks:
        target_api_info = forward_contents[group_rank].get(api_full_name)
        if not target_api_info:
            logger.warning("The api {} doesn't exist in rank {}.".format(api_full_name, group_rank))
            continue
        if target_api_info.get('used'):
            continue
        target_api_info['used'] = True
        args, kwargs, _ = get_api_info(target_api_info, api_name, real_data_paths[group_rank])
        all_args.append(args)
        all_kwargs.append(kwargs)
    return all_args, all_kwargs


if __name__ == '__main__':
    logger.info("Start to run distributed ut task.")
    _run_distributed()
    logger.info("End to run distributed ut task.")
