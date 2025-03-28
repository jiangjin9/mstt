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
import argparse


def parse_args(ignore_unknow_args=True):
    parser = argparse.ArgumentParser(description='Precheck Arguments')
    parser = _add_distributed_args(parser)
    parser = _add_check_args(parser)
    if ignore_unknow_args:
        args, _ = parser.parse_known_args()
    else:
        args = parser.parse_args()
    args.output = os.path.abspath(args.output)
    if not all([args.nproc_per_node, args.nnodes, args.node_rank, args.master_addr, args.master_port]):
        args.rank = int(os.getenv("RANK", "0"))
        args.node_rank = int(os.getenv('GROUP_RANK', '0'))
        args.local_rank = int(os.getenv("LOCAL_RANK", '0'))
        args.world_size = int(os.getenv("WORLD_SIZE", '8'))
        args.nproc_per_node = int(os.getenv("LOCAL_WORLD_SIZE", '8'))
        args.master_addr = os.getenv("MASTER_ADDR", 'localhost')
        args.master_port = int(os.getenv("MASTER_PORT", '6000'))
        args.nnodes = args.world_size / args.nproc_per_node
    return args


def _add_distributed_args(parser):
    group = parser.add_argument_group(title='distributed')

    group.add_argument('--nproc_per_node', type=int, required=False,
                       help='Number of processes to run per node', default=None)
    group.add_argument('--nnodes', type=int, required=False,
                       help='Total number of nodes in the distributed setup', default=None)
    group.add_argument('--node_rank', type=int, required=False,
                       help='Rank of the current node', default=None)
    group.add_argument('--master_addr', type=str, required=False,
                       help='IP address of the master node', default=None)
    group.add_argument('--master_port', type=int, required=False,
                       help='Port on the master node for communication', default=None)
    group.add_argument('--tensor-model-parallel-size', type=int, required=False,
                       help='Degree of tensor parallelism', default=1)
    group.add_argument('--pipeline-model-parallel-size', type=int, required=False,
                       help='Degree of pipeline parallelism', default=1)
    group.add_argument('--context-parallel-size', type=int, required=False,
                       help='Degree of context parallelism', default=1)
    group.add_argument('--expert-model-parallel-size', type=int, required=False,
                       help='Degree of expert parallelism', default=1)
    return parser


def _add_check_args(parser):
    group = parser.add_argument_group(title='check')
    group.add_argument('--output', type=str, required=False,
                       help='Output path', default="./output")
    group.add_argument('--check-type', type=str, required=False,
                       help='Environment precheck type', default="all")
    group.add_argument('--no-shared-storage', action='store_true', required=False,
                       help='shared storage')
    return parser
