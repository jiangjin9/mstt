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
import time
import logging

import torch

from msprof_analyze.precheck.env_check.analyze import TimeAnalyze
from msprof_analyze.precheck.common.file import File, FileOpen, FdOpen
from msprof_analyze.precheck.env_check.environment_check import HardwareCheck
from msprof_analyze.precheck.distributed_cluster.distributed_cluster_base import DistributedClusterBase


class HostDeviceBandwidthCheck(HardwareCheck):
    CHECK_TYPE = "hostdevicebandwidth"

    def __init__(self, args):
        super().__init__(args)
        self.dist = DistributedClusterBase()
        self.rank = self.dist.rank
        self.local_rank = self.dist.local_rank
        self.no_shared_storage = args.no_shared_storage

    @staticmethod
    def analyze(data_path: str, args):
        def analyze_bandwidth(input_path, output_path, direction):
            logging.info(f"=====Starting {direction} bandwidth analyze=====")

            data_path_dir = os.path.join(input_path, f"bandwidth_{direction}")
            # 数据收集
            bandwidth_all = {}
            for filename in os.listdir(data_path_dir):
                if filename.endswith(".json"):
                    filepath = os.path.join(data_path_dir, filename)
                    with FileOpen(filepath, 'r') as f:
                        data = json.load(f.file_reader)
                        bandwidth_all.update(data)

            # 分析输出
            bandwidth_analyze = TimeAnalyze(bandwidth_all)
            slow_rank, slow_data, min_ratio, isproblem = bandwidth_analyze.bandwidth_host_device()

            txt_path = os.path.join(output_path, f"bandwidth_{direction}.txt")
            os.makedirs(os.path.dirname(txt_path), exist_ok=True)

            if isproblem:
                with FdOpen(txt_path, 'w') as file:
                    file.write(f"The rank:{slow_rank} may have {direction} performance problem," \
                               f"its bandwidth is {slow_data}GB/s," \
                               f"the relative difference from the average bandwidth is {round(min_ratio * 100)}%." \
                               f"It is recommended to check and optimize the {direction} performance on the server.")
                logging.info(f"rank:{slow_rank} have {direction} performance problem.Please check in {txt_path}.")

            else:
                logging.info(f"No bandwidth performance problem found.")

            logging.info(f"=====Finishing {direction} bandwidth analyze=====")

        # =====host to device bandwidth=====
        analyze_bandwidth(data_path, args.output, direction='h2d')
        # =====device to host bandwidth=====
        analyze_bandwidth(data_path, args.output, direction='d2h')


    def collect(self, data_path: str):
        def collect_bandwidth(data_size, output_path, direction):
            if self.local_rank == 0:
                logging.info(f"=====Starting {direction} bandwidth collect=====")

            # 数据初始化
            data_path_dir = os.path.join(output_path, f"bandwidth_{direction}")
            bandwidth_dir = dict()
            if direction == 'h2d':
                tensor_trans = torch.rand(data_size, dtype=torch.float32).to('cpu')
            else:
                tensor_trans = torch.rand(data_size, dtype=torch.float32).to(f'npu:{self.local_rank}')

            # 数据收集
            start_time = time.time()
            for _ in range(100):
                tensor_trans.to(f'npu:{self.local_rank}' if direction == 'h2d' else 'cpu')
            end_time = time.time()
            transfer_time = end_time - start_time
            bandwidth_dir[self.rank] = 100 * data_size / transfer_time / (1024 ** 3)

            # 数据落盘
            json_path = os.path.join(data_path_dir, f"bandwidth_{direction}_{self.rank}.json")
            os.makedirs(os.path.dirname(json_path), exist_ok=True)
            with FdOpen(json_path, 'w') as json_file:
                json.dump(bandwidth_dir, json_file, ensure_ascii=False, indent=4)

            if self.local_rank == 0:
                logging.info(f"=====Finishing {direction} bandwidth collect=====")

        # 数据容量
        data_size = 256 * 1024 * 1024
        # =====host to device bandwidth=====
        collect_bandwidth(data_size, data_path, direction='h2d')
        # =====device to host bandwidth=====
        collect_bandwidth(data_size, data_path, direction='d2h')


if __name__ == "__main__":
    bandwidth_check = HostDeviceBandwidthCheck()
    bandwidth_check.collect()
    bandwidth_check.analyze()