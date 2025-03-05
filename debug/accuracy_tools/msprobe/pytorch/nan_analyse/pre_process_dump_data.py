# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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
import re
from typing import Any, Dict
from collections import OrderedDict

from msprobe.core.common.const import Const
from msprobe.core.common.log import logger
from msprobe.core.common.file_utils import load_json
from msprobe.pytorch.nan_analyse.api_info import APIInfo, AnomalyDetector


def _create_api_info(api_name: str, _data: Dict, call_index: int = 0, cur_rank: int = 0) -> APIInfo:
    """从原始数据创建APIInfo实例"""
    return APIInfo(
        api_name=api_name,
        input_args=_data.get(Const.INPUT_ARGS, []),
        input_kwargs=_data.get(Const.INPUT_KWARGS, {}),
        output_data=_data.get(Const.OUTPUT, []),
        call_index=call_index,
        cur_rank=cur_rank
    )


def extract_essential_operators(dump_data: Any, cur_rank: int, common_overflow_num=5):
    """
        减少内存占用，仅筛选出溢出、通信算子等，用于下一步构图
    """
    # 从数据中提取通信算子和nan等溢出问题算子，使用顺序dict保存结果
    # order dict性能与list+dict性能比较，是否对这里进行改造
    extract_opts = OrderedDict()
    detector = AnomalyDetector()  # 单例，无额外内存占用
    cnt = 0
    index = 0
    for api_name, value in dump_data.get('data', {}).items():
        api_info = _create_api_info(api_name, value, call_index=index, cur_rank=cur_rank)
        index += 1

        is_overflow, is_comm_op = detector.has_overflow(api_info), api_info.is_communication_op
        if cnt < common_overflow_num and is_overflow:
            extract_opts[api_name] = api_info
            cnt += 1
            continue

    return extract_opts


def process_on_all_ranks(base_path: str):
    all_rank_ops_data = {}

    # 获取所有rank目录
    for rank_dir in os.listdir(base_path):
        rank_path = os.path.join(base_path, rank_dir)
        if not os.path.isdir(rank_path) or not rank_dir.startswith('rank'):
            logger.warning(f"{rank_dir} is not a valid rank directory.")
            continue

        dump_file = os.path.join(rank_path, 'dump.json')
        if not os.path.exists(dump_file):
            logger.warning(f"{dump_file} does not exist for {rank_dir}")
            continue

        rank_id = get_rank_id(rank_dir)
        dump_data = load_json(dump_file)
        op_list = extract_essential_operators(dump_data, rank_id)

        if op_list:
            all_rank_ops_data[rank_id] = op_list
        else:
            logger.warning(f"No essential operators found for {rank_id}")

    return all_rank_ops_data


def get_rank_id(rank_dir: str) -> int:
    match = re.search(r'rank(\d+)', rank_dir)

    if not match:
        raise ValueError(f"Invalid rank directory: {rank_dir}")
    return int(match.group(1))


if __name__ == '__main__':
    file_path = 'test_data/all_reduce_data'

    data = process_on_all_ranks(file_path)
    logger.info(data)
