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

import argparse
import os


from msprobe.core.common.file_utils import check_file_or_directory_path, create_directory
from msprobe.core.common.utils import Const, MsprobeBaseException


def add_ir_parser_arguments(parser):
    parser.add_argument('--ir', type=str, required=True, help="Path to the graph file")
    parser.add_argument('--data', type=str, required=False, default=None, help="Path to data dir")
    parser.add_argument('--output', type=str, required=False, default="./", help="Path to output dir")
    #生成mapping用时间戳


# 补充安全校验
def check_args(args):
    args.api_info_file = os.path.abspath(args.api_info_file)
    check_file_or_directory_path(args.api_info_file)

    if args.out_path == "":
        args.out_path = "./"
    args.out_path = os.path.abspath(args.out_path)
    create_directory(args.out_path)

    if args.result_csv_path:
        args.result_csv_path = os.path.abspath(args.result_csv_path)
        check_file_or_directory_path(args.result_csv_path)
