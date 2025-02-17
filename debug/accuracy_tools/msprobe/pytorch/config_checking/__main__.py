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
import argparse
from msprobe.pytorch.config_checking.config_checker import ConfigChecker
from msprobe.pytorch.config_checking.utils.packing import extract_zip
from msprobe.pytorch.config_checking.utils.utils import load_json
from msprobe.pytorch.config_checking.checkers.base_checker import PackInput


def pack(config_filepath):
    ConfigChecker(config_filepath)


def compare(bench_zip_path, cmp_zip_path, outpath):
    ConfigChecker.compare(bench_zip_path, cmp_zip_path, outpath)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Configuration Checker!')
    parser.add_argument('-p', '--pack', help='Pack a directory into a zip file')
    parser.add_argument('-c', '--compare', nargs=2, help='Compare two zip files')
    parser.add_argument('-o', '--output', help='output path, default is current directory')
    args = parser.parse_args()
    if args.pack:
        pack(args.pack)
    elif args.compare:
        output_dirpath = args.output if args.output else "./config_check_result"
        compare(args.compare[0], args.compare[1], output_dirpath)
    else:
        parser.print_help()
