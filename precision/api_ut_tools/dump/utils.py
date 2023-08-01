import os
import shutil
import sys
from pathlib import Path
import numpy as np
from ..common.utils import print_error_log, CompareException, DumpException, Const, get_time, print_info_log, \
    check_mode_valid, get_api_name_from_matcher

from ..common.version import __version__

dump_count = 0
range_begin_flag, range_end_flag = False, False


class DumpConst:
    delimiter = '*'
    forward = 'forward'
    backward = 'backward' 


def write_npy(name, tensor):
    dump_path = DumpUtil.dump_path
    check_path(dump_path)
    npy_folder = os.path.join(dump_path, 'npy')
    if not os.path.exists(npy_folder):
        os.makedirs(npy_folder, mode=0o750)
    npy_path = os.path.join(npy_folder, name)
    np.save(npy_path, tensor)
    full_path = os.path.abspath(npy_path+'.npy')
    return full_path

def check_path(dump_path):
    if not os.path.exists(dump_path):
        raise ValueError(f"Path {dump_path} does not exist")



class DumpUtil(object):
    save_real_data = False
    dump_path = './random_data_jsons'
    dump_switch = None

    @staticmethod
    def set_dump_path(save_path):
        DumpUtil.dump_path = save_path
        DumpUtil.dump_init_enable = True

    @staticmethod
    def set_dump_switch(switch):
        DumpUtil.dump_switch = switch


    @staticmethod
    def get_dump_path():
        if DumpUtil.dump_path:
            return DumpUtil.dump_path

    @staticmethod
    def get_dump_switch():
        return DumpUtil.dump_switch == "ON"

