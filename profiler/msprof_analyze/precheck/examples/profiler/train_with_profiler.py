"""
Example Usage:
1. Single node training examples:
torchrun --nproc_per_node=8 \
            --nnodes=1 \
            --node_rank=0 \
            --master_addr="127.0.0.1" \
            --master_port=29500 \
            train_with_profiler.py \
            --example_name bert \
            --prof_output_dir ./profiler_output

2. Distributed training examples:

   # Multiple nodes (2 nodes, 8 GPUs each)
   # On node 0 (master node):
   torchrun --nproc_per_node=8 \
            --nnodes=2 \
            --node_rank=0 \
            --master_addr="192.168.1.1" \
            --master_port=29500 \
            train_with_profiler.py \
            --example_name bert \
            --prof_output_dir ./profiler_output

   # On node 1:
   torchrun --nproc_per_node=8 \
            --nnodes=2 \
            --node_rank=1 \
            --master_addr="192.168.1.1" \
            --master_port=29500 \
            train_with_profiler.py \
            --example_name bert \
            --prof_output_dir ./profiler_output

Distributed Training Parameters:
--nproc_per_node: Number of processes per node (typically number of GPUs)
--nnodes: Total number of nodes
--node_rank: Rank of current node (0 to nnodes-1)
--master_addr: IP address of master node
--master_port: Port for master node communication

Available Models:
- resnet: ResNet model implementation

Environment Variables (automatically set by torchrun):
- RANK: Global rank of the process
- WORLD_SIZE: Total number of processes
- LOCAL_RANK: Local rank within the current node
- MASTER_ADDR: Master node address
- MASTER_PORT: Master node port
"""

import os
import argparse
import ipaddress
import datetime
import logging
from typing import Optional, List

import torch
import torch_npu
import torch.nn as nn
import torch.distributed as dist
from torch.utils.data import Dataset, DataLoader
from tqdm import tqdm

try:
    from torch_npu.profiler import dynamic_profile as dp
except ImportError:
    dp = None

from msprof_analyze.precheck.examples.profiler.models import ExampleRegistry
from msprof_analyze.precheck.examples.profiler.dynamic_prof import get_dynamic_prof_config_path
from msprof_analyze.precheck.common.constant import Constant

logger = logging.getLogger(__name__)


class ProfilerCallback:
    """Callback for handling profiling operations"""

    def __init__(self, prof_save_dir,
                 is_dynamic=False, dynamic_prof_path=None):
        self.profiler = None
        self.is_dynamic = is_dynamic
        if is_dynamic:
            self.dynamic_prof_path = dynamic_prof_path if dynamic_prof_path else get_dynamic_prof_config_path()
        self.prof_save_dir = prof_save_dir

    def on_train_begin(self):
        if self.is_dynamic:
            dp.init(self.dynamic_prof_path)
            dist.barrier()
            if dist.get_rank() == 0:
                from msprof_analyze.precheck.examples.profiler.dynamic_prof import start_dynamic_profiler
                start_dynamic_profiler(self.dynamic_prof_path,
                                       self.prof_save_dir)
            self.profiler = dp
        else:
            experimental_config = torch_npu.profiler._ExperimentalConfig(
                aic_metrics=torch_npu.profiler.AiCMetrics.PipeUtilization,
                profiler_level=torch_npu.profiler.ProfilerLevel.Level2,
                l2_cache=False,
                data_simplification=False
            )
            self.profiler = torch_npu.profiler.profile(
                activities=[
                    torch_npu.profiler.ProfilerActivity.CPU,
                    torch_npu.profiler.ProfilerActivity.NPU
                ],
                with_stack=True,
                record_shapes=True,
                profile_memory=True,
                schedule=torch_npu.profiler.schedule(
                    wait=5, warmup=5, active=20, repeat=1, skip_first=10),
                experimental_config=experimental_config,
                with_flops=True,
                with_modules=True,
                on_trace_ready=torch_npu.profiler.tensorboard_trace_handler(
                    self.prof_save_dir)
            )
            self.profiler.__enter__()

    def on_step_end(self):
        if self.profiler:
            self.profiler.step()

    def on_train_end(self):
        if not self.is_dynamic and self.profiler:
            self.profiler.__exit__(None, None, None)


class Trainer:
    def __init__(
            self,
            model: nn.Module,
            dataloader: Optional[Dataset] = None,
            callbacks: Optional[List[ProfilerCallback]] = None,
            criterion: Optional[nn.Module] = None,
            optimizer: Optional[torch.optim.Optimizer] = None,
    ):
        self.model = model
        self.dataloader = dataloader
        self.callbacks = callbacks or []

        # Setup loss and optimizer with defaults
        self.criterion = criterion or nn.CrossEntropyLoss()
        self.optimizer = optimizer or torch.optim.Adam(self.model.parameters())

        # get dist config from env
        self.rank = int(os.environ.get("RANK", 0))
        self.world_size = int(os.environ.get("WORLD_SIZE", 1))
        self.local_rank = int(os.environ.get("LOCAL_RANK", 0))
        self.device = f"npu:{self.local_rank}"

        # Setup device and distributed training
        self.setup_distributed(self.rank, self.world_size, self.local_rank)

        # Move model and criterion to device
        self.model = self.model.to(self.device)
        self.criterion = self.criterion.to(self.device)

    @staticmethod
    def setup_distributed(rank, world_size, local_rank):
        if dist.is_initialized():
            return

        torch.npu.set_device(local_rank)
        dist.init_process_group(
            backend='hccl',
            rank=rank,
            world_size=world_size,
            timeout=datetime.timedelta(seconds=1800)
        )
        logger.info(f"[Rank {rank}] Initialized distributed training")

    def cleanup(self):
        """Explicitly cleanup distributed training resources"""
        if dist.is_initialized():
            dist.destroy_process_group()
            logger.info(f"[Rank {self.rank}] Destroyed distributed training")

    def train(self, epoch: int = 1):
        # Call training start callbacks
        for callback in self.callbacks:
            callback.on_train_begin()

        # Training loop
        for epoch_idx in range(epoch):
            if self.rank == 0:
                pbar = tqdm(
                    total=len(self.dataloader),
                    desc=f'Epoch {epoch_idx + 1}/{epoch}',
                    unit='batch'
                )

            for step, (inputs, labels) in enumerate(self.dataloader):
                # Move data to device
                inputs = inputs.to(self.device)
                labels = labels.to(self.device)

                # Forward pass
                self.optimizer.zero_grad()
                outputs = self.model(inputs)
                loss = self.criterion(outputs, labels)

                # Backward pass
                loss.backward()
                self.optimizer.step()

                if self.rank == 0:
                    pbar.update(1)
                    pbar.set_postfix({
                        'step': f'{step + 1}/{len(self.dataloader)}',
                        'loss': f'{loss.item():.4f}'
                    })

                dist.barrier()

                # Call step end callbacks
                for callback in self.callbacks:
                    callback.on_step_end()

            if self.rank == 0:
                pbar.close()

        # Call training end callbacks
        for callback in self.callbacks:
            callback.on_train_end()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--example_name', default='resnet',
                        choices=['resnet'],
                        help='Name of the example to run')
    parser.add_argument('--prof_output_dir', required=True)
    parser.add_argument('--static', action='store_true', required=False, default=False)
    args = parser.parse_args()

    # Get example configuration
    example_config = ExampleRegistry.get_example_config(args.example_name)

    # Create model and dataset
    model = example_config["model_class"](**example_config["model_args"])
    dataset = example_config["dataset_class"](**example_config["dataset_args"])

    # Create loss and optimizer (可选，使用默认值也可以)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

    # Create profiler callback
    profiler_callback = ProfilerCallback(
        args.prof_output_dir,
        is_dynamic=(not args.static)
    )

    dataloader = DataLoader(dataset, batch_size=example_config["batch_size"])

    # Initialize trainer
    trainer = Trainer(
        model=model,
        dataloader=dataloader,
        callbacks=[profiler_callback],
        criterion=criterion,  # 可选
        optimizer=optimizer,  # 可选
    )

    try:
        trainer.train()
    finally:
        trainer.cleanup()


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    try:
        main()
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=Constant.ENABLE_STACKTRACE_LOGGING)
        raise
