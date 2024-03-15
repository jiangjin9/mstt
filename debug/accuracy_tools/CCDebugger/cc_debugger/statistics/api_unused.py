#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import argparse
import json
import os
import stat
from pathlib import Path


def get_unused_api(fuzz_path: Path, fuzz_result_path: Path, store_path: Path):
    """
    获取模型中所用到的api和未使用fuzz扰动技术的api，并将结果存放至txt
    :param fuzz_path: 扰动算子列表
    :param fuzz_result_path：存放扰动结果的文件地址
    :param store_path: 存放结果的路径
    """
    fuzz_apis = list()
    with open(fuzz_path, 'r') as f:
        for line in f:
            line = line.strip()
            fuzz_apis.append(line.strip())
    with open(fuzz_result_path, 'r') as f:
        fuzz_result = json.load(f)
    used_api_dict = fuzz_result.get("used_api_dict")
    used_apis = used_api_dict.keys()
    flags = os.O_RDWR | os.O_TRUNC | os.O_CREAT
    modes = stat.S_IRUSR | stat.S_IWUSR
    os.makedirs(store_path, exist_ok=True)
    with os.fdopen(os.open(store_path.joinpath("model_apis.txt"), flags, modes), 'w') as f1, \
            os.fdopen(os.open(store_path.joinpath("not_fuzz_apis.txt"), flags, modes), 'w') as f2:
        for api in used_apis:
            f1.write(api + "\n")
            if api not in fuzz_apis:
                f2.write(api + "\n")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    current_path = Path(__file__).parent
    parser.add_argument('--fuzz_path', default=current_path.joinpath("../torch_api.txt"), type=Path,
                        help='fuzz api path')
    parser.add_argument('--result_path', type=Path, help='result data directory')
    parser.add_argument('--store_path', default=Path("./result"), type=Path, help='store result directory')

    args = parser.parse_args()
    get_unused_api(args.fuzz_path, args.result_path, args.store_path)
