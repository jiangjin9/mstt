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

from collections import OrderedDict
import os
from typing import List, Optional
import argparse
import json
import logging
from msprof_analyze.precheck.env_check.analyze import Timer
import torch
import torch_npu
from torch import distributed as dist
from msprof_analyze.precheck.distributed_cluster.distributed_cluster_base import DistributedClusterBase
from msprof_analyze.precheck.env_check.environment_check import HardwareCheck
from msprof_analyze.precheck.env_check.analyze import TimeAnalyze
from msprof_analyze.precheck.common.file import File, FileOpen, FdOpen


class CommunicationCheck(HardwareCheck):
    CHECK_TYPE = "communication"

    def __init__(self, args):
        super().__init__(args)
        self.proc_num = int(args.nproc_per_node)
        self.nodes = int(args.nnodes)
        self.output = args.output
        self.tp = args.tensor_model_parallel_size
        self.pp = args.pipeline_model_parallel_size
        self.cp = args.context_parallel_size
        self.ep = args.expert_model_parallel_size
        self.no_share_storage = args.no_shared_storage
        self.iteration = 5
        self.validate_parallel_strategy()
        self.world_size = self.proc_num * self.nodes
        self.node_rank = args.node_rank

    @staticmethod
    def analyze(data_path, args):
        """
        遍历指定路径下的所有JSON文件，并获取指定键对应的value
        """
        logging.info("Start to analyze Communication")
        file_name: str = 'communication_worse.txt'
        total_dict = {}
        result_dict = []

        json_files = list(File.get_json_files(data_path, 'comm.json'))
        if not json_files:
            raise FileNotFoundError(f"No JSON files found in {data_path}")
        for file in json_files:
            with FileOpen(file, 'r') as f:
                data = json.load(f.file_reader)
                total_dict.update(data)
        # 计算平均值，并分析当前结
        if len(total_dict) == 0:
            raise ValueError(f"No data found in {data_path}")
        ## reuse the analyze
        cpu_analyze = TimeAnalyze(total_dict)
        slow_rank, slow_time, _, isproblem = cpu_analyze.time_analyze()
        # 打印及保存结果
        if not isproblem:
            logging.info(f"No bad communication found")
        else:
            for rank, time in zip(slow_rank, slow_time):
                log_info = f"The performance of communication between rank {rank} cost {time}."
                result_dict.append(log_info)
            logging.info("*** Maybe there are some nodes with Communication problem. " + \
                        f"The result has been saved in file {file_name} at path {data_path}")
        with FdOpen(os.path.join(data_path, file_name), 'w') as f:
            for line in result_dict:
                f.write(line + '\n')
        logging.info("Finished the Communication analyze.")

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

    
    def perform_p2p_communication_async(self, 
                                        src_rank, 
                                        target_ranks, 
                                        tensor_send,
                                        tensor_recv):
        """
        Perform point-to-point communication asynchronously.
        """
        if len(target_ranks) <= 1:
            return None
        comm_ops = []
        p2p_results = {}
       
        for target_rank in target_ranks:
            send_tensor = tensor_send.clone()
            recv_tensor = tensor_recv.clone()
            start = torch_npu.npu.Event(enable_timing=True)
            end = torch_npu.npu.Event(enable_timing=True)
            start.record()
            if src_rank < target_rank:
                send_op = dist.isend(send_tensor, dst=target_rank)
                recv_op = dist.irecv(recv_tensor, src=target_rank)
                comm_ops.extend([send_op, recv_op])
            else:
                recv_op = dist.irecv(recv_tensor, src=target_rank)
                send_op = dist.isend(send_tensor, dst=target_rank)
                comm_ops.extend([recv_op, send_op])
            end.record()
            torch_npu.npu.synchronize()
            elapsed_time = start.elapsed_time(end)
            p2p_results[f"{src_rank}-{target_rank}"] = elapsed_time
        
        for op in comm_ops:
            op.wait()
        if send_tensor is not None:
            del send_tensor
        if recv_tensor is not None:
            del recv_tensor
        return p2p_results

    def finalize(self):
        self.dcb.destroy_comm()

    def initialize_tensor(self,
                          tensor_size=(3, 1024, 4096),
                          tensor_type=torch.float32):
        """initialize the tensor with the given size and type"""
        init_send_tensor = torch.randn(tensor_size, dtype=tensor_type).npu()
        init_recv_tensor = torch.empty(tensor_size, dtype=tensor_type).npu()
        return init_send_tensor, init_recv_tensor
    
    def get_file_path(self, file_path, file_name):
        """get the file path of the given file name"""
        if not os.path.exists(file_path):
            logging.info(f"path is not exist, creating output dir: {file_path}")
            os.makedirs(file_path)
        return os.path.join(file_path, file_name)
    
    def build_comm_group(self, self_rank):
        '''合并通信组，找到所有的p2p通信的对端卡'''
        dp_ranks = self.dcb.get_data_parallel_group_ranks()
        tp_ranks = self.dcb.get_tensor_parallel_group_ranks()
        pp_ranks = self.dcb.get_pipeline_parallel_group_ranks()
        cp_ranks = self.dcb.get_context_parallel_group_ranks()
        ep_ranks = self.dcb.get_expert_parallel_group_ranks()
        groups = [dp_ranks, tp_ranks, pp_ranks, cp_ranks, ep_ranks]
        target_ranks = set()
        for group in groups:
            target_ranks.update(group)
        target_ranks.remove(self_rank)
        return list(target_ranks)
            
    
    def get_group_name(self):
        if len(self.group_names_list) == 0:
            return []
        return self.group_names_list
        
    def collect(self, data_path):
        """Perform point-to-point communication between ranks in the group"""
        self.initialize()
        rank = dist.get_rank()
        if rank == 0:
            logging.info("Start to collect the communication")
        target_ranks = self.build_comm_group(rank)
        result = {}
        init_send_tensor, init_recv_tensor = self.initialize_tensor()
        dist.barrier()
        for _ in range(self.iteration):
            result_p2p = self.perform_p2p_communication_async(rank, target_ranks, init_send_tensor, init_recv_tensor)
            for key, value in result_p2p.items():
                if key in result:
                    result[key] += (value / self.iteration)
                else:
                    result[key] = (value / self.iteration)
        
        self.dump_tmp_file(result, data_path)
        dist.barrier()
       
        if dist.get_rank() == 0:
            logging.info("Finished to collect the communication")
        self.finalize()

    def dump_tmp_file(self, data, save_dir):
        """save data to file as node_x_rank_y.json"""
        cur_rank = dist.get_rank()
        if self.node_rank is None:
            raise ValueError("NODE_RANK environment variable is not set.")
        if data is None:
            raise ValueError(f"data is not created by rank {cur_rank}, please check this")
        dump_path = self.get_file_path(save_dir, f"node_{self.node_rank}_rank_{cur_rank}_comm.json")
        try:
            with FdOpen(dump_path, 'w') as f:
                json.dump(data, f, indent=4)
        except Exception as e:
            logging.error(f"An error occurred while rank {cur_rank} saving data to {dump_path}: {e}")

   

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