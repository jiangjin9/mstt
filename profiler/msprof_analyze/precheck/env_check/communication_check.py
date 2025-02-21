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
from msprof_analyze.precheck.env_check.environment_check import HardwareCheck
import os
import torch
from torch import distributed as dist
import torch_npu
import time

class CommunicationCheck(HardwareCheck):
    CHECK_TYPE = "communication"

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

    def check(self):
        pass

class Timer:
    def __init__(self):
        self._time = {}
        self.started = False

    def __call__(self, name):
        if name in ['delta', 'start', 'stop']:
            return self._time.get(name)
        else:
            raise ValueError(f"the input name {name} is not correct. Valid names are ['delta', 'start', 'stop'].")

    def start(self):
        if not self.started:
            self.started = True
            self._time['start'] = time.time()

    def stop(self):
        if self.started:
            self._time['stop'] = time.time()
            self.delta()
            self.started = False

    def delta(self):
        start_time = self._time.get('start')
        stop_time = self._time.get('stop')
        if start_time and stop_time:
            self._time['delta'] = stop_time - start_time
        else:
            print("Cannot calculate delta time as start or stop time is missing.")


class comm_state:
    @staticmethod
    def init_communication():
        required_env_vars = ["RANK", "WORLD_SIZE", "LOCAL_RANK"]
        for var in required_env_vars:
            if var not in os.environ:
                raise ValueError(f"Environment variable {var} is not set.")
        rank = int(os.environ["RANK"])
        world_size = int(os.environ["WORLD_SIZE"])
        local_rank = int(os.environ["LOCAL_RANK"])
        torch.npu.set_device(local_rank)
        init_method = 'tcp://'
        master_ip = os.getenv('MASTER_ADDR', 'localhost')
        master_port = os.getenv('MASTER_PORT', '6000')
        init_method += master_ip + ':' + master_port
        dist.init_process_group(
            backend='hccl',
            world_size=world_size,
            rank=rank,
            init_method=init_method,
        )
        print(
            f'Initializing dist with rank: {dist.get_rank()}, world size: {dist.get_world_size()}'
        )
        dist.barrier()

    @staticmethod
    def is_pipeline_first_stage(group):
        if group is None:
            raise ValueError(f"no group is insert for check pp first stage")
        return dist.get_rank(group) == 0

    @staticmethod
    def is_pipeline_last_stage(group):
        if group is None:
            raise ValueError(f"no group is insert for check pp last stage")
        return dist.get_rank(group) == dist.get_world_size(group) - 1

    @staticmethod
    def destroy_comm(to_destroy: bool):
        if dist.is_initialized() and to_destroy:
            dist.destroy_process_group()
            print(f"p2p test is finished. please check the collected data")


def get_rank_to_next():
    pipeline_group = get_pipeline_group()
    cur_rank = dist.get_rank(pipeline_group)
    world_size = dist.get_world_size(pipeline_group)
    return (cur_rank + 1) % world_size


def get_rank_to_prev():
    pipeline_group = get_pipeline_group()
    cur_rank = dist.get_rank(pipeline_group)
    world_size = dist.get_world_size(pipeline_group)
    return (cur_rank - 1) % world_size

def get_pipeline_group():
    return dist.group.WORLD

def get_cur_rank():
    return dist.get_rank(dist.group.WORLD)


def get_word_size():
    pipeline_group = get_pipeline_group()


def forward_comm(
    timer: Timer
):
    tensor_shape = (8192, 1, 5120)
    tensor_send = torch.randn(tensor_shape, dtype=torch.float32).npu()
    comm_state.init_communication()

    try:
        pipeline_group = get_pipeline_group()
        cur_rank = get_cur_rank()
        group_size = get_word_size()
        timer.start()
        if comm_state.is_pipeline_first_stage(pipeline_group):
            work_send = dist.isend(tensor=tensor_send, dst=get_rank_to_next(), group=pipeline_group)
            work_send.wait()
            timer.stop()
            delta_time = timer('delta')
            #print(f"this is rank 0, i am going to send data to next_rank, cost time {delta_time}")
        elif comm_state.is_pipeline_last_stage(pipeline_group):
            recv_tensor = torch.empty(tensor_shape, dtype=torch.float32).npu()
            work_recv = dist.irecv(tensor=recv_tensor, src=get_rank_to_prev(), group=pipeline_group)
            work_recv.wait()
            timer.stop()
            delta_time = timer('delta')
            #print(f"this is last rank, i received data, cost time {delta_time} and stopped the forward propagation.")
        else:
            recv_tensor = torch.empty(tensor_shape, dtype=torch.float32).npu()
            work_recv = dist.irecv(tensor=recv_tensor, src=get_rank_to_prev(), group=pipeline_group)
            work_recv.wait()
            timer.stop()
            delta_time = timer('delta')
            #print(f"i am rank {cur_rank}, i got the tensor, cost time is {delta_time} and am going to send to {get_rank_to_next()}")
            timer.start()
            
            #print(f'>>>>>> start to collect send time after recv')
            timer.start()
            work_send = dist.isend(tensor=recv_tensor, dst=get_rank_to_next(), group=pipeline_group)
            work_send.wait()
            timer.stop()
            delta_time = timer('delta')
            print(f"i am rank {cur_rank}, i sent the tensor, cost time is {delta_time} and am going to send to {get_rank_to_prev()}")
        dist.barrier()

    except ValueError as e:
        print(f"ValueError: {e}")
    except RuntimeError as e:
        cur_rank = dist.get_rank(dist.group.WORLD)
        print(f"Rank {cur_rank} encountered a runtime error: {e}")

    finally:
        comm_state.destroy_comm(True)


if __name__ == "__main__":
    timer = Timer()
    forward_comm(timer=timer)

