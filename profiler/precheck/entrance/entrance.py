# Copyright (c) 2024 Huawei Technologies Co., Ltd
# All rights reserved.
#
# Licensed under the BSD 3-Clause License  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://opensource.org/licenses/BSD-3-Clause
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import datetime
import os
from typing import List
import logging

import torch
import torch_npu
import torch.distributed as dist

from analyze.analyze import Analysis
from common.config import Config
from manager.group_manager import GroupManager
from test_op.test_op import Statistics
from common.utils import setup_logging

setup_logging()

class Entrance:
    statistics_list = []
    INVAILD_VALUE = -1
    @staticmethod
    def generate_tensor(statistics_list: List[Statistics], local_rank) -> any:
        return torch.Tensor([[s.rank_id, s.e2e_time, s.total_time, s.free_time, s.max_time, s.min_time,
                              s.size, s.bandwidth, s.count] for s in statistics_list]).npu(local_rank)
    
    @staticmethod
    def gather_rank_data(tensor, local_rank) -> list:
        logging.info("gather rank data, %s", local_rank)
        dist.barrier()
        gather_list = []
        rank_size = GroupManager().get_rank_size()
        rank = GroupManager().get_rank()
        if local_rank == 0:
            for _ in range(rank_size):
                gather_list.append((torch.zeros(len(Config.CHECK_LIST), 9)).npu(local_rank))
        dist.gather(tensor, gather_list = gather_list, dst= rank // rank_size * rank_size, group = GroupManager().get_local_group())
        if rank_size == 0:
            logging.info("rank_size is 0")
            return gather_list
        if rank % rank_size == 0:
            rank_tensor = torch.stack(gather_list)
            gather_list = []
            if rank == 0:
                for _ in range(GroupManager().get_world_size() // rank_size):
                    gather_list.append((torch.zeros(rank_size, len(Config.CHECK_LIST), 9)).npu(local_rank))
            dist.gather(rank_tensor, gather_list = gather_list, dst= 0, group=GroupManager().get_gather_group())
        return gather_list
    
    def run(self) -> int:
        rank = GroupManager().get_rank()
        local_rank = GroupManager().get_local_rank()
        statistics_list = ['']* len(Config.CHECK_LIST)
        logging.info("start run, rank is %s, local_rank is %s", rank, local_rank)
        if Config.CHECK_LIST is None:
            logging.warning("CHECK_LIST is None")
            return self.INVAILD_VALUE
        for op_name, op_func in Config.CHECK_LIST.items():
            statistics_list[op_name.value] = op_func(rank=local_rank).run()
            if local_rank == 0:
                logging.info("%s is finished", str(op_name).split('.')[-1])
        tensor = self.generate_tensor(statistics_list, local_rank)
        gather_list = self.gather_rank_data(tensor, local_rank)
        if Analysis().analyze(rank=rank, gather_list=gather_list):
            return 0
        return 0

    def main(self: any) -> None:
        torch.npu.set_device(int(os.environ['LOCAL_RANK']))
        dist.init_process_group(backend='hccl', rank=int(os.environ['RANK']), world_size=int(os.environ['WORLD_SIZE']), timeout=datetime.timedelta(seconds=1800))
        self.run()