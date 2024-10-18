import os
import time
import sys
import re
import warnings
import torch
import torch.distributed as dist

from kj600.const import Const

warnings.filterwarnings("ignore", category=UserWarning, message="torch.distributed")

FILE_MAX_SIZE = 10 * 1024 * 1024 * 1024
FILE_NAME_MAX_LENGTH = 255
DIRECTORY_MAX_LENGTH = 4096
FILE_NAME_VALID_PATTERN = r"^[a-zA-Z0-9_.:/-]+$"


def _print_log(level, msg, end='\n'):
    current_time = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(int(time.time())))
    pid = os.getgid()
    print(current_time + "(" + str(pid) + ")-[" + level + "]" + msg, end=end)
    sys.stdout.flush()


def _print_info_log(info_msg, end='\n'):
    """
    Function Description:
        print info log.
    Parameter:
        info_msg: the info message.
    """
    _print_log("INFO", info_msg, end=end)


def _print_error_log(error_msg):
    """
    Function Description:
        print error log.
    Parameter:
        error_msg: the error message.
    """
    _print_log("ERROR", error_msg)


def _print_warn_log(warn_msg):
    """
    Function Description:
        print warn log.
    Parameter:
        warn_msg: the warning message.
    """
    _print_log("WARNING", warn_msg)


print_method_map = {
    Const.INFO: _print_info_log,
    Const.WARNING: _print_warn_log,
    Const.ERROR: _print_error_log
}


def print_log_with_rank(msg: str, rank: int, level: str):
    """Logs a message with a specified rank and log level.

    Args:
        msg (str): The message to log.
        rank (int): The rank to check against. If -1, logs from current rank.
        level (str): The log level ('INFO', 'ERROR', 'WARNING').
    """
    print_method = print_method_map.get(level, _print_info_log)
    if dist.is_initialized():
        if rank == dist.get_rank() or rank == Const.CURRENT_RANK:
            print_method(f'[RANK{dist.get_rank()}]{msg}')
    else:
        print_method(msg)


def get_param_struct(param):
    res = {}
    if isinstance(param, (tuple, list)):
        res['config'] = f'{type(param).__name__}[{len(param)}]'
        for i, x in enumerate(param):
            res[i] = f'size={tuple(x.shape)}, dtype={x.dtype}' if torch.is_tensor(x) else x
    elif torch.is_tensor(param):
        res['config'] = 'tensor'
        res['tensor'] = f'size={tuple(param.shape)}, dtype={param.dtype}'
    else:
        res['config'] = f'{type(param)}'
        print_log_with_rank(f'Not support type({type(param)}) now, please check the type of param {param}', 
                            Const.CURRENT_RANK, Const.WARNING)
    return res


def check_link(path):
    abs_path = os.path.abspath(path)
    if os.path.islink(abs_path):
        raise RuntimeError("The path is a soft link.")


def check_path_length(path, name_length_limit=None):
    file_max_name_length = name_length_limit if name_length_limit else FILE_NAME_MAX_LENGTH
    if len(path) > DIRECTORY_MAX_LENGTH or \
            len(os.path.basename(path)) > file_max_name_length:
        raise RuntimeError("The file path length exceeds limit.")


def check_path_pattern_vaild(path):
    if not re.match(FILE_NAME_VALID_PATTERN, path):
        raise RuntimeError("The file path contains special characters.")


def check_path_readability(path):
    if not os.access(path, os.R_OK):
        raise RuntimeError("The file path is not readable.")


def check_path_writability(path):
    if not os.access(path, os.W_OK):
        raise RuntimeError("The file path is not writable.")


def check_file_size(file_path, max_size=FILE_MAX_SIZE):
    file_size = os.path.getsize(file_path)
    if file_size >= max_size:
        raise RuntimeError("The file size excess limit.")


def check_path_exists(path):
    if not os.path.exists(path):
        raise RuntimeError("The file path does not exist.")


def check_file_valid(path):
    check_path_exists(path)
    check_link(path)
    real_path = os.path.realpath(path)
    check_path_length(real_path)
    check_path_pattern_vaild(real_path)
    check_file_size(real_path)


def check_file_valid_readable(path):
    check_file_valid(path)
    check_path_readability(path)


def check_file_valid_writable(path):
    check_file_valid(path)
    check_path_writability(path)
    

def make_file_safety(file_path: str, permission=0o640):
    if os.path.islink(file_path):
        raise RuntimeError(f"Invalid soft link path: {file_path}")
    file_real_path = os.path.realpath(file_path)
    if os.path.exists(file_real_path):
        return
    parent_path = os.path.dirname(file_real_path)
    if not os.path.exists(parent_path):
        os.makedirs(parent_path, mode=0o750, exist_ok=True)
    if not os.access(parent_path, os.W_OK):
        raise PermissionError(f"The path {parent_path} is not writable!")
    try:
        os.close(os.open(file_real_path, os.O_WRONLY | os.O_CREAT, permission))
    except OSError as e:
        raise RuntimeError("Can't create file: " + file_real_path) from e
    os.chmod(file_real_path, permission)


def create_directory(dir_path):
    dir_path = os.path.realpath(dir_path)
    try:
        os.makedirs(dir_path, mode=0o750, exist_ok=True)
    except OSError as ex:
        raise RuntimeError("Failed to create directory. Please check the path permission or disk space.") from ex
    
def validate_ops(ops):
    if not isinstance(ops, list):
        raise Exception("ops should be a list")
    if not ops:
        raise Exception("ops is required to calculate metrics")
    valid_ops = []
    for op in ops:
        if op not in Const.OP_LIST:
            print_log_with_rank(f"given op {op} is not supported. Optional ops: {Const.OP_LIST}", 
                                Const.CURRENT_RANK, Const.WARNING)
        else:
            valid_ops.append(op)
    return valid_ops


def validate_config(config):
    ops = config.get("ops", [])
    config["ops"] = validate_ops(ops)
    