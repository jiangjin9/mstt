import os
import sys
import time
import argparse

import tqdm
import torch
import torch_npu
import torch.distributed as dist
import torch.multiprocessing as mp


from msprobe.core.common.file_utils import FileChecker, write_csv, create_directory
from msprobe.core.common.const import Const, FileCheckConst, CompareConst
from msprobe.core.compare.utils import check_and_return_dir_contents
from msprobe.pytorch.hook_module.wrap_distributed import distributed_func
from msprobe.pytorch.common.log import logger
from msprobe.pytorch.common.parse_json import parse_json_info_forward_backward
from msprobe.pytorch.api_accuracy_checker.run_ut.run_ut_utils import generate_device_params
from msprobe.pytorch.api_accuracy_checker.run_ut.run_ut import get_api_info
from msprobe.pytorch.api_accuracy_checker.run_ut.distributed_function_registry import distributed_func_registry
from msprobe.pytorch.api_accuracy_checker.common.utils import extract_basic_api_segments


current_time = time.strftime("%Y%m%d%H%M%S")
RESULT_FILE_NAME = "accuracy_checking_result_" + current_time + ".csv"
RESULT_CSV_HEADER = [['API_NAME', 'RANK', 'COMPARE_RESULT', 'MESSAGE']]


def cleanup():
    dist.destroy_process_group()


def distributed_setup(rank, world_size, master_ip, master_port):
    init_method = 'tcp://' + master_ip + ':' + master_port
    dist.init_process_group(backend='hccl', init_method=init_method,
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
        distributed_api = parse_distributed_api(forward_content)
        forward_contents.append(distributed_api)
        real_data_paths.append(real_data_path)
    
    out_path = args.out_path if args.out_path else Const.DEFAULT_PATH
    create_directory(out_path)
    out_path_checker = FileChecker(out_path, FileCheckConst.DIR, ability=FileCheckConst.WRITE_ABLE)
    out_path = out_path_checker.common_check()
    result_file_path = os.path.join(out_path, RESULT_FILE_NAME)
    write_csv(RESULT_CSV_HEADER, result_file_path)
    run_distributed_check(forward_contents, real_data_paths, result_file_path)


def run_distributed_check(forward_contents, real_data_paths, result_file_path):
    white_list = []
    for rank, forward_content in enumerate(forward_contents):
        logger.info("Start to check distributed api in rank {}.".format(rank))
        
        for api_full_name, api_info_dict in forward_content.items():
            _, api_name = extract_basic_api_segments(api_full_name)
            if api_name not in white_list:
                continue
            if api_info_dict.get('used'):
                continue
            
            group_ranks, group_id = get_group_info(api_full_name, api_info_dict)
            if not group_ranks or not group_id:
                logger.warning("The api {} doesn't support distributed check.".format(api_full_name))
                continue
            all_args, all_kwargs = get_distributed_args_kwargs(forward_contents, api_full_name, 
                                                               real_data_paths, group_ranks)
            try:
                distributed_check(api_full_name, all_args, all_kwargs, group_ranks, result_file_path)
                import traceback; traceback.print_exc()
            except Exception as e:
                logger.error("The api {} in rank {} distributed check failed.".format(api_full_name, rank))
                logger.error(e)


def distributed_check(api_full_name, all_args, all_kwargs, group_ranks, result_file_path):
    _, api_name = extract_basic_api_segments(api_full_name)
    nprocs = len(group_ranks)
    distributed_config = {}
    distributed_config['api_full_name'] = api_full_name
    distributed_config['api_name'] = api_name
    distributed_config['group_ranks'] = group_ranks
    distributed_config['all_args'] = all_args
    distributed_config['all_kwargs'] = all_kwargs
    distributed_config['result_file_path'] = result_file_path
    benchmark_function = distributed_func_registry.compare_functions(api_name)
    distributed_config['benchmark_result'] = benchmark_function(all_args, all_kwargs)
    distributed_config['master_ip'] = '127.0.0.1'
    distributed_config['master_port'] = '2688'
    distributed_config['world_size'] = nprocs
    
    mp.spawn(run_hccl,
             args=(distributed_config,),
             nprocs=nprocs)
    
def run_hccl(rank, distributed_config):
    local_rank = distributed_config['group_ranks'][rank]
    torch_npu.npu.set_device(local_rank)
    world_size = distributed_config['world_size']
    master_ip = distributed_config['master_ip']
    master_port = distributed_config['master_port']
    distributed_setup(rank, world_size, master_ip, master_port)
    api_full_name = distributed_config['api_full_name']
    api_name = distributed_config['api_name']
    rank_args = distributed_config['all_args'][rank]
    rank_kwargs = distributed_config['all_kwargs'][rank]
    result_file_path = distributed_config['result_file_path']
    benchmark_result = distributed_config['benchmark_result']
    device_args, device_kwargs = generate_device_params(rank_args, rank_kwargs, False, api_name)
    logger.info("Start to check distributed api {} in rank {}.".format(api_full_name, local_rank))
    distributed_func.get(api_name)(*device_args, **device_kwargs)
    # dist.barrier()
    compare_function = distributed_func_registry.get_compare_function(api_name)
    status = compare_function(device_args, benchmark_result)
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


def get_group_info(api_full_name, api_info_dict):
    group = api_info_dict.get('input_kwargs', {}).get('group')
    if not group:
        logger.warning("The api {} doesn't have group info.".format(api_full_name))
        return None, None
    group_ranks = group.get('group_ranks')
    if not group_ranks:
        logger.warning("The group of api {} doesn't have group_ranks info.".format(api_full_name))
        return None, None
    group_id = group.get('group_id')
    if not group_id:
        logger.warning("The group of api {} doesn't have group_id info.".format(api_full_name))
        return None, None
    return group_ranks, group_id


if __name__ == '__main__':
    logger.info("Start to run distributed ut task.")
    _run_distributed()
    logger.info("End to run distributed ut task.")
