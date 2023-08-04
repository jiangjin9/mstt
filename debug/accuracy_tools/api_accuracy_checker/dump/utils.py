import os
import shutil
import sys
from pathlib import Path
import numpy as np
from api_accuracy_checker.common.utils import print_error_log, CompareException, DumpException, Const, get_time, print_info_log, \
    check_mode_valid, get_api_name_from_matcher

class DumpConst:
    delimiter = '*'
    forward = 'forward'
    backward = 'backward' 

def create_folder(path):
    if not os.path.exists(path):
        os.makedirs(path, mode=0o750)
    return path

def write_npy(file_path, tensor):
    if os.path.exists(file_path):
        raise ValueError(f"File {file_path} already exists")
    np.save(file_path, tensor)
    full_path = os.path.abspath(file_path)
    return full_path

def set_dump_switch(switch):
    DumpUtil.set_dump_switch(switch)

class DumpUtil(object):
    dump_switch = "None"
    target_iter_range = 1
    call_num = 0

    @staticmethod
    def set_dump_switch(switch):
        DumpUtil.dump_switch = switch

    @staticmethod
    def get_dump_switch():
        return DumpUtil.dump_switch == "ON"
    
    @staticmethod
    def incr_iter_num_maybe_exit():
        if DumpUtil.call_num == DumpUtil.target_iter_range :
            DumpUtil.dump_switch = "ON"
        elif DumpUtil.call_num > DumpUtil.target_iter_range:
            raise Exception("Model pretest: exit after iteration {}".format(DumpUtil.target_iter_range))
        else:
            DumpUtil.dump_switch = "OFF"
        DumpUtil.call_num += 1

def iter_tracer(func):
    def func_wrapper(*args, **kwargs):
        DumpUtil.dump_switch = "OFF "
        result = func(*args, **kwargs)
        DumpUtil.incr_iter_num_maybe_exit()
        return result
    return func_wrapper