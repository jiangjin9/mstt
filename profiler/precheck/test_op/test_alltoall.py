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
import torch
import torch_npu

from common.constant import Constant
from manager.group_manager import GroupManager
from test_op.test_op import TestOp,Statistics
import torch.distributed as dist
from torch.distributed.distributed_c10d import _world

class TestAlltoAll(TestOp):
    def __init__(self : any, pre_train: int=10, train: int=100, rank: int = 0) -> None:
        super().__init__(pre_train, train, rank)
        
    def run(self: any) -> Statistics:
        rank_size = GroupManager().get_rank_size()
        group = GroupManager().get_local_group()
        stream = torch_npu.npu.current_stream()
        input_tensor = [torch.rand((8192,8192), requires_grad=True).npu(self.rank) for _ in range(rank_size)]
        output_tensor = [torch.empty((8192,8192), requires_grad=True).npu(self.rank) for _ in range(rank_size)]
        s = Statistics()
        s.rank_id = GroupManager().get_rank()
        s.size = self.calculate_tensor_size_g(output_tensor[self.rank])
        for i in range(self.pre_train + self.train):
            if i < self.pre_train:
                dist.all_to_all(output_tensor, input_tensor, group=group)
                stream.synchronize()
                continue
            elif i == self.pre_train:
                dist.barrier(group=group)
                e_start = torch_npu.npu.Event(enable_timing=True)
                stream.record_event(e_start)
            start_event = torch_npu.npu.Event(enable_timing=True)
            stream.record_event(start_event)
            dist.all_to_all(output_tensor, input_tensor, group=group)
            stream.synchronize()
            end_event = torch_npu.npu.Event(enable_timing=True)
            stream.record_event(end_event)
            dur_time = start_event.elapsed_time(end_event)
            s.total_time += dur_time
            s.max_time = max(s.max_time, dur_time)
            s.min_time = min(s.min_time, dur_time)
            s.count += 1
        stream.synchronize()
        e_end = torch_npu.npu.Event(enable_timing=True)
        stream.record_event(e_end)
        s.e2e_time = e_start.elapsed_time(e_end)
        s.free_time = s.e2e_time - s.total_time
        s.bandwidth = s.size * s.count* rank_size / s.total_time * Constant.MILLI_SECOND
        dist.barrier(group=group)
        del output_tensor
        torch_npu.npu.empty_cache()
        return s