#!/usr/bin/env python
# coding=utf-8
#
# Copyright (c), Huawei Technologies Co., Ltd. 2024-2024.All rights reserved.
#
import logging
import argparse
import multiprocessing
import os.path
import shutil
import subprocess
import sys
from logging.handlers import TimedRotatingFileHandler
import platform

BUILD_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BUILD_DIR, "log")
OUTPUT_DIR = os.path.join(BUILD_DIR, "output")
HOME_DIR = os.path.dirname(BUILD_DIR)


def init_log():
    """init log config"""
    logging.basicConfig(format='[%(asctime)s] [%(levelname)s] %(message)s', level=logging.INFO)


def execute_cmd(cmd, work_path):
    proc = subprocess.Popen(cmd, cwd=work_path, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for line in iter(proc.stdout.readline, b''):
        logging.info(line.decode('utf-8').strip())
    for line in iter(proc.stderr.readline, b''):
        logging.error(line.decode('utf-8').strip())
    proc.communicate(timeout=600)
    return proc.returncode


def build_backend(args):
    generator = 'Ninja'
    build_dir = os.path.join(BUILD_DIR, 'scalar', 'build')
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    output_dir = os.path.join(BUILD_DIR, 'scalar', 'output', platform.system(), platform.machine())
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    if args.build_release:
        build_type = 'release'
    else:
        build_type = 'debug'
    load_cmd = [
        'cmake', '-S', HOME_DIR, '-G', generator, '-DCMAKE_BUILD_TYPE=' + build_type,
                                                  '-DCMAKE_LIBRARY_OUTPUT_DIRECTORY=' + output_dir,
                                                  "-DCMAKE_RUNTIME_OUTPUT_DIRECTORY=" + output_dir, '-B', build_dir
    ]
    ret = execute_cmd(load_cmd, BUILD_DIR)
    if ret is None:
        logging.error("Loading cmake timeout")
        return False
    if ret != 0:
        logging.error("Loading cmake failed")
        return False
    build_cmd = [
        'cmake', '--build', '.', '--target', 'Scalar', '-j'
    ]
    ret = execute_cmd(build_cmd, build_dir)
    if ret is None:
        logging.error("Build timeout")
        return False
    if ret != 0:
        logging.error("Build failed")
        return False
    return True


def build_scalar(args):
    # 后端编译
    logging.info("Begin build scalar")
    if not build_backend(args):
        return False
    return True


def build_plugins(args):
    if args.build_test:
        build_scalar_test(args)
    if not build_scalar(args):
        sys.exit(-1)
    sys.exit(0)

def build_scalar_test(args):
    generator = 'Ninja'
    build_dir = os.path.join(BUILD_DIR, 'scalar', 'build')
    if not os.path.exists(build_dir):
        os.makedirs(build_dir)
    output_dir = os.path.join(BUILD_DIR, 'scalar', 'output', 'cpp_coverage', platform.system(), platform.machine())
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
    if args.build_release:
        build_type = 'release'
    else:
        build_type = 'debug'
    load_cmd = [
        'cmake', '-S', HOME_DIR, '-G', generator, '-DCMAKE_BUILD_TYPE=' + build_type,
                                                  '-DCMAKE_LIBRARY_OUTPUT_DIRECTORY=' + output_dir,
                                                  "-DCMAKE_RUNTIME_OUTPUT_DIRECTORY=" + output_dir, '-B', build_dir
    ]
    ret = execute_cmd(load_cmd, BUILD_DIR)
    if ret is None:
        logging.error("Loading cmake timeout")
        return False
    if ret != 0:
        logging.error("Loading cmake failed")
        return False
    build_cmd = [
        'cmake', '--build', '.', '--target', 'Scalar_test', '-j'
    ]
    ret = execute_cmd(build_cmd, build_dir)
    if ret is None:
        logging.error("Build timeout")
        return False
    if ret != 0:
        logging.error("Build failed")
        return False
    return True


if __name__ == '__main__':
    init_log()
    parser = argparse.ArgumentParser()
    parser.add_argument('--release', dest='build_release', action='store_true', help='build release')
    parser.add_argument('--test', dest='build_test', action='store_true', help='build test')
    args = parser.parse_args()
    build_plugins(args)
