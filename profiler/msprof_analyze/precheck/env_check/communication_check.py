# Copyright (c) 2025, Huawei Co., Ltd.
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
from typing import List, Optional
import argparse
import json
import logging
from analyze import Timer
import torch
import torch_npu
from torch import distributed as dist
from msprof_analyze.precheck.distributed_cluster.distributed_cluster_base import DistributedClusterBase
from msprof_analyze.precheck.env_check.environment_check import HardwareCheck


class CommunicationCheck(HardwareCheck):
    CHECK_TYPE = "communication"

    def __init__(self, args):
        super().__init__(args)
        self.world_size = args.world_size
        self.output = args.output if args is not None else "./"
        self.tp = args.tensor_model_parallel_size
        self.pp = args.pipeline_model_parallel_size
        self.cp = args.context_model_parallel_size
        self.ep = args.expert_model_parallel_size
        self.validate_parallel_strategy()
        self.initialize()
        self.rank = dist.get_rank()
        self.no_share_storage = False or args.no_shared_storage 
        self.tmp_path = '/tmp/p2p_test' 

    def validate_parallel_strategy(self):
        if self.tp * self.pp * self.cp * self.ep == 0:
            raise ValueError(
                f"The value of parallel strategy is not correct, "
                f"tp:{self.tp}, pp:{self.pp}, cp:{self.cp}, ep:{self.ep}"
            )

    def initialize(self):
        self.dcb = DistributedClusterBase()
        if not dist.is_initialized():
            self.dcb.initialize_cluster_distributed()
        self.dcb.initialize_communication_group(self.tp, self.pp, self.cp, self.ep)
    
    def perform_p2p_communication_async(self, comm_ranks, tensor_send, tensor_recv, proc_group):
        """
        Perform point-to-point communication asynchronously.
        """
        send_ops = []
        recv_ops = []
        if not self.is_pipeline_last_rank(comm_ranks):
            send_ops.append(
                dist.isend(
                    tensor=tensor_send,
                    dst=self.get_rank_to_next(ranks=comm_ranks),
                    group=proc_group
                )
            )

        if not self.is_pipeline_first_rank(comm_ranks):
            tensor_recv_next = torch.empty(tensor_send.size(), dtype=torch.float32).npu()
            recv_ops.append(
                dist.irecv(
                    tensor=tensor_recv_next,
                    src=self.get_rank_to_prev(ranks=comm_ranks),
                    group=proc_group
                )
            )

        # 等待接收操作完成
        for op in recv_ops:
            op.wait()

        if not self.is_pipeline_first_rank(comm_ranks):
            send_ops.append(
                dist.isend(
                    tensor=tensor_recv_next,
                    dst=self.get_rank_to_prev(ranks=comm_ranks),
                    group=proc_group
                )
            )

        if not self.is_pipeline_last_rank(comm_ranks):
            recv_ops.append(
                dist.irecv(
                    tensor=tensor_recv,
                    src=self.get_rank_to_next(ranks=comm_ranks),
                    group=proc_group
                )
            )

        # 等待所有发送和接收操作完成
        for op in send_ops + recv_ops:
            op.wait()

    # 获取dp大小
    def get_dp_size(self):
        # 返回world_size除以tp、pp、cp、ep的乘积
        return self.world_size // (self.tp * self.pp * self.cp)

    def comm_group_destroy(self):
        """destroy the communication groups"""
        self.dcb.destroy_comm()

    def get_rank_to_next(self, ranks):
        cur_index = ranks.index(dist.get_rank())
        return ranks[(cur_index + 1) % len(ranks)]

    def get_rank_to_prev(self, ranks):
        cur_index = ranks.index(dist.get_rank())
        return ranks[(cur_index - 1) % len(ranks)]

    def get_comm_group(self, group_ranks):
        if group_ranks is None:
            raise ValueError("The group is None, please check again")
        for sub in group_ranks:
            if dist.get_rank() in sub:
                return sub
        raise ValueError("Failed to find the current group")

    def is_pipeline_first_rank(self, group):
        return dist.get_rank() == group[0]

    def is_pipeline_last_rank(self, group):
        return dist.get_rank() == group[-1]

    def comm_group_create(self):
        group_names_list = []
        group_info_dict = {}
        if self.get_dp_size() > 1:
            group_names_list.append("dp")
            group_info_dict["dp"] = [self.dcb.get_data_parallel_group_ranks(), 
                                     self.dcb.get_data_parallel_group()]
        if self.tp > 1:
            group_names_list.append("tp")
            group_info_dict["tp"] = [self.dcb.get_tensor_parallel_group_ranks(), 
                                     self.dcb.get_tensor_parallel_group()]
        if self.pp > 1:
            group_names_list.append("pp")
            group_info_dict["pp"] = [self.dcb.get_pipeline_parallel_group_ranks(), 
                                     self.dcb.get_pipeline_parallel_group()]
        if self.ep > 1:
            group_names_list.append("ep")
            group_info_dict["ep"] = [self.dcb.get_expert_parallel_group_ranks(), 
                                     self.dcb.get_expert_parallel_group()]
        if self.cp > 1:
            group_names_list.append("cp")
            group_info_dict["cp"] = [self.dcb.get_context_parallel_group_ranks(), 
                                     self.dcb.get_context_parallel_group()]
        return group_names_list, group_info_dict
    
    def get_group_name(self):
        if len(self.group_names_list) ==0:
            return self.group_names_list
        

    def p2p_comm(self, iteration: int = 5, batch_size=(32, 4096, 8192)):
        """Perform point-to-point communication between ranks in the group"""
        group_names_list, group_info_dict = self.comm_group_create()
        local_cost = {"rank": dist.get_rank()}
        if len(group_names_list) == 0:
            raise ValueError("The tensor-parallel, pipeline-parallel, data-parallel, "
                     "expert-parallel, context-parallel is set less than 2, "
                     "no peer communication can be created")
        tensor_send = torch.randn(batch_size, dtype=torch.float32).npu()
        tensor_recv = torch.empty(batch_size, dtype=torch.float32).npu()
        for group_name in group_names_list:
            ranks, proc_group = group_info_dict[group_name]
            local_cost[group_name] = []
            if len(ranks) <= 1:
                raise ValueError(f"Failed to start communication group {group_name},"
                                 f"since the group is {ranks}.")
            for i in range(iteration):
                if dist.get_rank() == 0:
                    logging.info(f">>Start communication: {group_name}, iteration: {i}")
                tensor_send.uniform_(-1, 1)
                if i == 0:
                    dist.barrier()
                timer = Timer()
                timer.start()
                self.perform_p2p_communication_async(ranks, tensor_send, tensor_recv, proc_group)
                timer.stop()
                local_cost[group_name].append(timer.delta)
            local_cost[f"{group_name}_avg_cost"] = sum(local_cost[group_name]) / iteration
        if self.no_share_storage:
            self.collect(local_cost, self.tmp_path)
        else:
            tmp_dir = os.path.join(self.output, 'tmp')
            if not os.path.exists(tmp_dir):
                os.makedirs(tmp_dir)
            self.collect(local_cost, tmp_dir)
            
    def get_file_path(self, file_path, file_name):
        """get the file path of the given file name"""
        if not os.path.exists(file_path):
            logging.info(f"path is not exist, creating output dir: {file_path}")
            os.makedirs(file_path)
        return os.path.join(file_path, file_name)

    def collect(self, data, save_dir):
        """save data to file as worker_x_rank_y.json"""
        cur_rank = dist.get_rank()
        worker_id = os.getenv("GROUP_RANK")
        if worker_id is None:
            raise ValueError("GROUP_ID environment variable is not set.")
        if data is None:
            raise ValueError(f"data is not created by rank {cur_rank}, please check this")
        dump_path = self.get_file_path(save_dir, f"worker_{worker_id}_rank_{cur_rank}.json")
        try:
            with open(dump_path, 'w') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logging.error(f"An error occurred while rank {cur_rank} saving data to {dump_path}: {e}")


    def collect(self):

        """
        遍历指定路径下的所有JSON文件，并获取指定键对应的value
        :param path: 指定的路径
        :param target_key: 要查找的键
        :return: 包含文件路径和对应值的字典
        """
        result = {}
        if self.rank != 0:
            return
        # 生成所有JSON文件的路径
        json_files = (os.path.join(root, file) for root, _, files in os.walk(save_dir) for file in files if file.endswith('.json'))
        for file_path in json_files:
            try:
                # 打开并加载JSON文件
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for key in data:
                        result.setdefault(key, []).append(data[key])
            except json.JSONDecodeError:
                print(f"Error decoding JSON in {file_path}")
            except Exception as e:
                print(f"An error occurred while processing {file_path}: {e}")
        with open(self.output + "/communication_check.json", "w") as f:
            json.dump(result, f, indent=4)

    def analyze(self, save_dir):
        """
        遍历指定路径下的所有JSON文件，并获取指定键对应的value
        :param path: 指定的路径
        :param target_key: 要查找的键
        :return: 包含文件路径和对应值的字典
        """
        result = {}
        # 生成所有JSON文件的路径
        json_files = (os.path.join(root, file) for root, _, files in os.walk(save_dir) for file in files if file.endswith('.json'))
        for file_path in json_files:
            try:
                # 打开并加载JSON文件
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for key in data:
                        result.setdefault(key, []).append(data[key])
            except json.JSONDecodeError:
                print(f"Error decoding JSON in {file_path}")
            except Exception as e:
                print(f"An error occurred while processing {file_path}: {e}")
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--world_size", type=int, default=16, required=True)
    parser.add_argument("--output", type=str, default="./env_check.json")
    parser.add_argument("--tensor_model_parallel_size", type=int, default=4, required=True)
    parser.add_argument("--pipeline_model_parallel_size", type=int, default=4, required=True)
    parser.add_argument("--context_model_parallel_size", type=int, default=1, required=True)
    parser.add_argument("--expert_model_parallel_size", type=int, default=1, required=True)
    args = parser.parse_args()

    comm_check = CommunicationCheck(args=args)
    comm_check.p2p_comm()
    comm_check.comm_group_destroy()