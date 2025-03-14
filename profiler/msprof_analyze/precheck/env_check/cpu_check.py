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
from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.env_check.environment_check import HardwareCheck
from msprof_analyze.precheck.common.file import File, FileOpen, FdOpen
from msprof_analyze.precheck.distributed_cluster.distributed_cluster_base import DistributedClusterBase


class CPUCheck(HardwareCheck):
    CHECK_TYPE = "cpu"

    def __init__(self, args):
        super().__init__(args)
        self.dist = DistributedClusterBase()
        self.rank = self.dist.rank
        self.node_rank = self.dist.node_rank
        self.local_rank = self.dist.local_rank
        self.no_shared_storage = args.no_shared_storage
        self.data_path = os.path.join(args.output, f"{Constant.DATA_DIR}/cpucheck")
        self.output = dict()

    @staticmethod
    def analyze(data_path: str, **kwargs):
        data_path = os.path.join(data_path, f"cpucheck")
        # 数据处理
        time_all = {}
        for filename in os.listdir(data_path):
            if filename.endswith(".json"):
                filepath = os.path.join(data_path, filename)
                with FileOpen(filepath, 'r') as f:
                    data = json.load(f)
                    time_all.update(data)

        # 分析输出
        logger = logging.getLogger(f"cpucheck")
        logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        handler.setLevel(logging.INFO)
        formatter = logging.Formatter('%(asctime)s - %(message)s')
        handler.setFormatter(formatter)
        logger.addHandler(handler)

        cpu_analyze = TimeAnalyze(time_all)
        slow_rank, slow_time, max_ratio, isproblem = cpu_analyze.time_analyze()

        if isproblem:
            logger.info(f"The CPU:{slow_rank} may have performance issues," \
                        f"its calculation time is {slow_time}ms," \
                        f"the relative difference from the average calculation time is {round(max_ratio * 100)}%." \
                        f"It is recommended to check and optimize the CPU performance on the server.")

        else:
            logger.info(f"CPUs are working well, no performance issues found.")

        logger.removeHandler(handler)

    def cpu_matmul(self, cpu_id):
        # 读取矩阵参数
        with open('msprof_analyze/precheck/env_check/matmul_shape.yaml', 'r', encoding='utf-8') as f:
            shape_dict = yaml.safe_load(f.read())
        batch_size = shape_dict['batch_size']
        seq_len = shape_dict['seq_len']
        hidden_size = shape_dict['hidden_size']
        intermediate_size = shape_dict['intermediate_size']

        # 执行多次矩阵运算：mat_c + mat_a × mat_b
        for _ in range(10):
            mat_a = torch.randn(batch_size, seq_len, hidden_size).to(f'cpu:{cpu_id}')
            mat_b = torch.randn(batch_size, hidden_size, intermediate_size).to(f'cpu:{cpu_id}')
            mat_c = torch.randn(seq_len, intermediate_size).to(f'cpu:{cpu_id}')
            torch.addbmm(mat_c, mat_a, mat_b)

    def collect(self, data_path: str):
        data_path = os.path.join(data_path, f"cpucheck")
        cpu_ids = os.cpu_count()
        torch.set_num_threads(cpu_ids)

        for cpu_id in range(cpu_ids):
            # 创建事件对象，用于记录运算的开始和结束时间
            start_event = torch_npu.npu.Event(enable_timing=True)
            end_event = torch_npu.npu.Event(enable_timing=True)

            start_event.record()
            self.cpu_matmul(cpu_id) 
            end_event.record()

            # 同步当前流，确保全部运算均已完成
            torch_npu.npu.current_stream().synchronize()
            cpu_time = start_event.elapsed_time(end_event)
            self.output[cpu_id] = cpu_time

        # 数据落盘
        json_path = os.path.join(data_path, f"cpucheck_{self.node_rank}.json")
        os.makedirs(os.path.dirname(json_path), exist_ok=True)
        with FdOpen(json_path, 'w') as json_file:
            json.dump(self.output, json_file, ensure_ascii=False, indent=4)


if __name__ == "__main__":
    cpu_check = CPUCheck()
    cpu_check.collect()
    cpu_check.analyze()