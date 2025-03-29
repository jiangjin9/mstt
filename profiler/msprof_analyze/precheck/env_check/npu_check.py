# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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
import logging

import yaml

import torch
import torch_npu

from msprof_analyze.precheck.env_check.analyze import TimeAnalyze
from msprof_analyze.precheck.common.file import File, FileOpen, FdOpen
from msprof_analyze.precheck.env_check.environment_check import HardwareCheck
from msprof_analyze.precheck.distributed_cluster.distributed_cluster_base import DistributedClusterBase


class NPUCheck(HardwareCheck):
    CHECK_TYPE = "npu"

    def __init__(self, args):
        super().__init__(args)
        self.dist = DistributedClusterBase()
        self.rank = self.dist.rank
        self.local_rank = self.dist.local_rank
        self.no_shared_storage = args.no_shared_storage
        self.output = dict()

    @staticmethod
    def analyze(data_path: str, args):
        logging.info("=====Starting npucheck analyze=====")

        data_path = os.path.join(data_path, f"npucheck")
        # 数据处理
        time_all = {}
        for filename in os.listdir(data_path):
            if filename.endswith(".json"):
                filepath = os.path.join(data_path, filename)
                with FileOpen(filepath, 'r') as f:
                    data = json.load(f.file_reader)
                    time_all.update(data)

        # 分析输出
        npu_analyze = TimeAnalyze(time_all)
        slow_rank, slow_time, max_ratio, isproblem = npu_analyze.time_analyze()

        txt_path = os.path.join(args.output, f"npucheck.txt")
        os.makedirs(os.path.dirname(txt_path), exist_ok=True)

        if isproblem:
            with FdOpen(txt_path, 'w') as file:
                file.write(f"The rank:{slow_rank} may have npu performance problem," \
                           f"its calculation time is {slow_time}ms," \
                           f"the relative difference from the average calculation time is {round(max_ratio * 100)}%." \
                           f"It is recommended to check and optimize the NPU performance on the server.")
            logging.info(f"rank:{slow_rank} have npu performance problem.Please check in {txt_path}.")

        else:
            logging.info(f"NPUs are working well, no performance problem found.")

        logging.info("=====Finishing npucheck analyze=====")

    def npu_matmul(self, npu_id):
        # 读取矩阵参数
        env_check_dir = os.path.dirname(__file__)
        yaml_file = os.path.join(env_check_dir, 'matmul_shape.yaml')
        with FileOpen(yaml_file, 'r') as f:
            shape_dict = yaml.safe_load(f.file_reader)
        batch_size = shape_dict['batch_size']
        seq_len = shape_dict['seq_len']
        hidden_size = shape_dict['hidden_size']
        intermediate_size = shape_dict['intermediate_size']

        # 执行多次矩阵运算：mat_c + mat_a × mat_b
        torch_npu.npu.set_device(npu_id)
        for _ in range(10):
            mat_a = torch.randn(batch_size, seq_len, hidden_size)
            mat_b = torch.randn(batch_size, hidden_size, intermediate_size)
            mat_c = torch.randn(seq_len, intermediate_size)
            torch.addbmm(mat_c, mat_a, mat_b)

    def collect(self, data_path: str):
        if self.local_rank == 0:
            logging.info("=====Starting npucheck collect=====")
        data_path = os.path.join(data_path, f"npucheck")
        # 创建事件对象，用于记录运算的开始和结束时间
        start_event = torch_npu.npu.Event(enable_timing=True)
        end_event = torch_npu.npu.Event(enable_timing=True)

        start_event.record()
        self.npu_matmul(self.local_rank) 
        end_event.record()

        # 同步当前流，确保全部运算均已完成
        torch_npu.npu.current_stream().synchronize()
        npu_time = start_event.elapsed_time(end_event)
        self.output[self.rank] = npu_time

        # 数据落盘
        json_path = os.path.join(data_path, f"npucheck_{self.rank}.json")
        os.makedirs(os.path.dirname(json_path), exist_ok=True)
        with FdOpen(json_path, 'w') as json_file:
            json.dump(self.output, json_file, ensure_ascii=False, indent=4)

        if self.local_rank == 0:
            logging.info("=====Finishing npucheck collect=====")


if __name__ == "__main__":
    npu_check = NPUCheck()
    npu_check.collect()
    npu_check.analyze()