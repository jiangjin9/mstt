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
import socket
import logging
from functools import wraps
from datetime import timedelta
from typing import List, Optional
from msprof_analyze.precheck.collect.collector import Collector

import torch
import torch_npu


def singleton(cls):
    instances = {}

    @wraps(cls)
    def get_instance(*args, **kwargs):
        if cls not in instances:
            instances[cls] = cls(*args, **kwargs)
        return instances[cls]

    return get_instance


@singleton
class DistributedClusterBase:
    def __init__(self):
        required_env_vars = [
            'WORLD_SIZE',
            'GROUP_RANK',
            'RANK',
            'LOCAL_RANK',
            'LOCAL_WORLD_SIZE',
            'MASTER_ADDR'
        ]
        missing_vars = [var for var in required_env_vars if os.getenv(var) is None]
        if missing_vars:
            raise RuntimeError("Please launch using `torchrun` and properly configure the distributed parameters!")

        self.world_size = int(os.getenv('WORLD_SIZE'))              # 获取总卡数
        self.node_rank = int(os.getenv('GROUP_RANK'))               # 获取当前节点Rank编号
        self.rank = int(os.getenv('RANK'))                          # 获取当前device的全局rank编号
        self.local_rank = int(os.getenv('LOCAL_RANK'))              # 获取当前device的local rank编号
        self.local_world_size = int(os.getenv('LOCAL_WORLD_SIZE'))  # 获取每节点device数量
        device_per_node = torch_npu.npu.device_count()
        if self.local_rank >= device_per_node:
            raise RuntimeError("The `local_rank` should be less than the number of NPUs on each node!")
        if self.local_world_size <= 0 or self.local_world_size > device_per_node:
            raise RuntimeError("The `local_world_size` should be greater than 0 and less than or equal to \
            the number of NPUs on each node!")
        self.nnodes = self.world_size // self.local_world_size      # 获取总节点数
        if self.node_rank < 0 or self.node_rank >= self.nnodes:
            raise RuntimeError("The `node_rank` should be greater than or equal to 0 and less than `nnodes`!")
        self.master_addr = os.getenv("MASTER_ADDR")                 # 获取master节点ip
        self.master_port = int(os.getenv("MASTER_PORT", 6000))      # 获取master节点port，默认为6000
        self.hostname = socket.gethostname()                        # 获取当前节点hostname

        self.data_parallel_size = None
        self.tensor_model_parallel_size = None
        self.pipeline_model_parallel_size = None
        self.context_parallel_size = None
        self.expert_model_parallel_size = None

        self.num_tensor_model_parallel_groups = None
        self.num_pipeline_model_parallel_groups = None

        self.comm_timeout = None
        
        self.data_parallel_group = None
        self.data_parallel_group_ranks = None
        self.context_parallel_group = None
        self.context_parallel_group_ranks = None
        self.tensor_model_parallel_group = None
        self.tensor_model_parallel_group_ranks = None
        self.pipeline_model_parallel_group = None
        self.pipeline_model_parallel_group_ranks = None
        self.expert_model_parallel_group = None
        self.expert_model_parallel_group_ranks = None

        self.all_data_parallel_group_ranks = []
        self.all_tensor_parallel_group_ranks = []
        self.all_pipeline_parallel_group_ranks = []
        self.all_context_parallel_group_ranks = []
        self.all_expert_parallel_group_ranks = []

        logging.basicConfig(level=logging.DEBUG)

    @staticmethod
    def collect_global_info(
        send_file_dir,
        receive_file_dir,
        split_file_size=None,
        time_out=1800,
        log_file=None,
        **kwargs
    ):
        """将全部节点搜集的日志汇聚到master节点，共享存储不需要该操作

        Args:
            send_file_dir: 各节点待传输文件路径
            receive_file_dir: 文件传输至master节点的目的路径
            split_file_size: 每节点每次传输文件切片大小，默认为（片上可用内存 / 子通信域rank数）
            time_out: 整个数据汇聚模块的超时时间，单位秒，默认1800s
            log_file: 日志文件落盘路径，默认打屏输出
        """
        collector = Collector()
        args_dict = {
            "input_file_dir": send_file_dir,
            "output_file_dir": receive_file_dir,
            "nnodes": kwargs.get("nnodes", 0),
            "node_rank": kwargs.get("node_rank", 0),
            "master_addr": kwargs.get("master_addr", "localhost"),
            "master_port": kwargs.get("master_port", 6000),
            "master_rank_num": kwargs.get("nproc_per_node", 8),
            "split_file_size": split_file_size,
            "time_out": time_out,
            "log_file": log_file
        }
        collector.run(args_dict)

    def print_rank0(self, msg):
        if self.rank == 0:
            logging.info(str(msg))
    
    def initialize_cluster_distributed(self):
        """全局初始化：调用torch.distributed的init_process_group()进行分布式通信初始化。
        """
        if not torch.distributed.is_initialized():
            self.print_rank0("Initializing the distributed cluster...")
            torch.distributed.init_process_group(
                    backend="hccl",
                    world_size=self.world_size,
                    rank=self.rank,
                )
        self.print_rank0("The distributed cluster has been initialized!")

        torch.npu.set_device(self.local_rank)

    def create_data_parallel_groups(self):
        for i in range(self.pipeline_model_parallel_size):
            start_rank = i * self.num_pipeline_model_parallel_groups
            end_rank = (i + 1) * self.num_pipeline_model_parallel_groups
            for j in range(self.context_parallel_size * self.tensor_model_parallel_size):
                ranks = range(
                    start_rank + j, end_rank, self.context_parallel_size * self.tensor_model_parallel_size
                )
                group = torch.distributed.new_group(ranks, timeout=self.comm_timeout, backend="hccl")
                self.all_data_parallel_group_ranks.append(list(ranks))
                if self.rank in ranks:
                    self.data_parallel_group = group
                    self.data_parallel_group_ranks = ranks

    def create_tensor_model_parallel_groups(self):
        for i in range(self.num_tensor_model_parallel_groups):
            ranks = range(i * self.tensor_model_parallel_size, (i + 1) * self.tensor_model_parallel_size)
            group = torch.distributed.new_group(ranks, timeout=self.comm_timeout, backend="hccl")
            self.all_tensor_parallel_group_ranks.append(list(ranks))
            if self.rank in ranks:
                self.tensor_model_parallel_group = group
                self.tensor_model_parallel_group_ranks = ranks

    def create_pipeline_model_parallel_groups(self):
        for i in range(self.num_pipeline_model_parallel_groups):
            ranks = range(i, self.world_size, self.num_pipeline_model_parallel_groups)
            group = torch.distributed.new_group(ranks, timeout=self.comm_timeout, backend="hccl")
            self.all_pipeline_parallel_group_ranks.append(list(ranks))
            if self.rank in ranks:
                self.pipeline_model_parallel_group = group
                self.pipeline_model_parallel_group_ranks = ranks

    def create_context_parallel_groups(self):
        for i in range(self.pipeline_model_parallel_size):
            for j in range(self.data_parallel_size):
                start_rank = (
                    i * self.num_pipeline_model_parallel_groups
                    + j * self.tensor_model_parallel_size * self.context_parallel_size
                )
                end_rank = (
                    i * self.num_pipeline_model_parallel_groups
                    + (j + 1) * self.tensor_model_parallel_size * self.context_parallel_size
                )
                for k in range(self.tensor_model_parallel_size):
                    ranks = range(start_rank + k, end_rank, self.tensor_model_parallel_size)
                    group = torch.distributed.new_group(ranks, timeout=self.comm_timeout, backend="hccl")
                    self.all_context_parallel_group_ranks.append(list(ranks))
                    if self.rank in ranks:
                        self.context_parallel_group = group
                        self.context_parallel_group_ranks = ranks

    def create_expert_model_parallel_groups(self):
        tensor_and_data_group_size: int = self.tensor_model_parallel_size * self.data_parallel_size
        num_tensor_and_data_groups: int = self.world_size // tensor_and_data_group_size
        tensor_and_expert_group_size: int = self.tensor_model_parallel_size * self.expert_model_parallel_size
        num_expert_groups: int = self.data_parallel_size // self.expert_model_parallel_size
        for i in range(num_tensor_and_data_groups):
            for j in range(num_expert_groups):
                start_rank = i * tensor_and_data_group_size + j * tensor_and_expert_group_size
                end_rank = i * tensor_and_data_group_size + (j + 1) * tensor_and_expert_group_size
                for k in range(self.tensor_model_parallel_size * self.context_parallel_size):
                    ranks = range(
                        start_rank + k, end_rank, self.tensor_model_parallel_size * self.context_parallel_size
                    )
                    group = torch.distributed.new_group(ranks, timeout=self.comm_timeout, backend="hccl")
                    self.all_expert_parallel_group_ranks.append(list(ranks))
                    if self.rank in ranks:
                        self.expert_model_parallel_group = group
                        self.expert_model_parallel_group_ranks = ranks
    
    def initialize_communication_group(
        self,
        tensor_model_parallel_size,
        pipeline_model_parallel_size,
        context_parallel_size,
        expert_model_parallel_size,
        distributed_timeout_minutes=30,
    ):
        """子通信域初始化：根据提供的world_size、tp、pp、cp、ep值，生成dp、tp、pp、cp、ep五个子通信域
        
        Args: 
            tensor_model_parallel_size: TP的设定值
            pipeline_model_parallel_size: PP的设定值
            context_parallel_size: CP的设定值
            expert_model_parallel_size: EP的设定值
            distributed_timeout_minutes: 针对进程组执行操作设定的超时时间，默认30min
        """
        # 检查是否初始化，并获取world_size
        if not torch.distributed.is_initialized():
            raise RuntimeError("Please first execute `initialize_cluster_distributed()` \
            to perform the distributed global initialization.")

        # 校验tp, pp, cp给定参数是否合理
        if (
            self.world_size
            % (tensor_model_parallel_size * pipeline_model_parallel_size * context_parallel_size)
            != 0
        ):
            raise RuntimeError(
                f"world_size ({self.world_size}) is not divisible by tensor_model_parallel_size "
                f"({tensor_model_parallel_size}) x pipeline_model_parallel_size ({pipeline_model_parallel_size}) "
                f"x context_parallel_size ({context_parallel_size})"
            )

        # 计算dp
        data_parallel_size: int = self.world_size // (
            tensor_model_parallel_size * pipeline_model_parallel_size * context_parallel_size
        )

        # 校验ep设置
        if data_parallel_size % expert_model_parallel_size != 0:
            raise RuntimeError(
                f"data_parallel_size ({data_parallel_size}) is not divisible by expert_model_parallel_size "
            )

        # 不支持同时开启ep、cp
        if expert_model_parallel_size > 1 and context_parallel_size > 1:
            raise RuntimeError(
                f"combination of expert model prallellism and context parallelism is not supported"
            )

        self.data_parallel_size = data_parallel_size
        self.tensor_model_parallel_size = tensor_model_parallel_size
        self.pipeline_model_parallel_size = pipeline_model_parallel_size
        self.context_parallel_size = context_parallel_size
        self.expert_model_parallel_size = expert_model_parallel_size
        
        self.num_tensor_model_parallel_groups: int = self.world_size // self.tensor_model_parallel_size
        self.num_pipeline_model_parallel_groups: int = self.world_size // self.pipeline_model_parallel_size

        self.comm_timeout = timedelta(minutes=distributed_timeout_minutes)

        self.print_rank0("data parallel: " + str(self.data_parallel_size))
        self.print_rank0("tensor parallel: " + str(self.tensor_model_parallel_size))
        self.print_rank0("pipeline parallel: " + str(self.pipeline_model_parallel_size))
        self.print_rank0("context parallel: " + str(self.context_parallel_size))
        self.print_rank0("expert parallel: " + str(self.expert_model_parallel_size))

        self.create_data_parallel_groups()
        self.create_tensor_model_parallel_groups()
        self.create_pipeline_model_parallel_groups()
        self.create_context_parallel_groups()
        self.create_expert_model_parallel_groups()
        
        self.print_rank0("all data parallel group ranks: " + str(self.all_data_parallel_group_ranks))
        self.print_rank0("all tensor parallel group ranks: " + str(self.all_tensor_parallel_group_ranks))
        self.print_rank0("all pipeline parallel group ranks: " + str(self.all_pipeline_parallel_group_ranks))
        self.print_rank0("all context parallel group ranks: " + str(self.all_context_parallel_group_ranks))
        self.print_rank0("all expert parallel group ranks: " + str(self.all_expert_parallel_group_ranks))
    
    # 获取data-parallel分组
    def get_data_parallel_group(self):
        if self.data_parallel_group is None:
            raise RuntimeError("The data-parallel groups are not initialized!")
        else:
            return self.data_parallel_group

    def get_data_parallel_group_ranks(self):
        if self.data_parallel_group_ranks is None:
            raise RuntimeError("The data-parallel groups are not initialized!")
        else:
            return self.data_parallel_group_ranks

    def get_all_data_parallel_group_ranks(self):
        if not self.all_data_parallel_group_ranks:
            raise RuntimeError("The data-parallel groups are not initialized!")
        else:
            return self.all_data_parallel_group_ranks

    # 获取tensor model-parallel分组
    def get_tensor_parallel_group(self):
        if self.tensor_model_parallel_group is None:
            raise RuntimeError("The tensor model-parallel groups are not initialized!")
        else:
            return self.tensor_model_parallel_group

    def get_tensor_parallel_group_ranks(self):
        if self.tensor_model_parallel_group_ranks is None:
            raise RuntimeError("The tensor model-parallel groups are not initialized!")
        else:
            return self.tensor_model_parallel_group_ranks

    def get_all_tensor_parallel_group_ranks(self):
        if not self.all_tensor_parallel_group_ranks:
            raise RuntimeError("The tensor model-parallel groups are not initialized!")
        else:
            return self.all_tensor_parallel_group_ranks

    # 获取pipeline model-parallel分组
    def get_pipeline_parallel_group(self):
        if self.pipeline_model_parallel_group is None:
            raise RuntimeError("The pipeline model-parallel groups are not initialized!")
        else:
            return self.pipeline_model_parallel_group

    def get_pipeline_parallel_group_ranks(self):
        if self.pipeline_model_parallel_group_ranks is None:
            raise RuntimeError("The pipeline model-parallel groups are not initialized!")
        else:
            return self.pipeline_model_parallel_group_ranks

    def get_all_pipeline_parallel_group_ranks(self):
        if not self.all_pipeline_parallel_group_ranks:
            raise RuntimeError("The pipeline model-parallel groups are not initialized!")
        else:
            return self.all_pipeline_parallel_group_ranks

    # 获取context-parallel分组
    def get_context_parallel_group(self):
        if self.context_parallel_group is None:
            raise RuntimeError("The context-parallel groups are not initialized!")
        else:
            return self.context_parallel_group

    def get_context_parallel_group_ranks(self):
        if self.context_parallel_group_ranks is None:
            raise RuntimeError("The context-parallel groups are not initialized!")
        else:
            return self.context_parallel_group_ranks

    def get_all_context_parallel_group_ranks(self):
        if not self.all_context_parallel_group_ranks:
            raise RuntimeError("The context-parallel groups are not initialized!")
        else:
            return self.all_context_parallel_group_ranks

    # 获取expert-parallel分组
    def get_expert_parallel_group(self):
        if self.expert_model_parallel_group is None:
            raise RuntimeError("The expert model-parallel groups are not initialized!")
        else:
            return self.expert_model_parallel_group

    def get_expert_parallel_group_ranks(self):
        if self.expert_model_parallel_group_ranks is None:
            raise RuntimeError("The expert model-parallel groups are not initialized!")
        else:
            return self.expert_model_parallel_group_ranks

    def get_all_expert_parallel_group_ranks(self):
        if not self.all_expert_parallel_group_ranks:
            raise RuntimeError("The expert model-parallel groups are not initialized!")
        else:
            return self.all_expert_parallel_group_ranks

    def destroy_comm(self):
        """销毁全部通信组，释放资源
        """
        torch.distributed.destroy_process_group()
        if not torch.distributed.is_initialized():
            self.print_rank0("All communication group have been destroyed!")
