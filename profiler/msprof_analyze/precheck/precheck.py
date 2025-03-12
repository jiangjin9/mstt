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
import logging
import tarfile
import subprocess

from msprof_analyze.precheck.runner.__main__ import get_conda_envs_info
from msprof_analyze.precheck.arguments import parse_args
from msprof_analyze.precheck.env_check.check_item_factory import CheckItemFactory
from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.distributed_cluster.distributed_cluster_base import DistributedClusterBase


class Precheck:

    @staticmethod
    def start_env_precheck(**kwargs):
        master_addr = kwargs.get("master_addr", "localhost")
        master_port = kwargs.get("master_port", 6000)
        nproc_per_node = kwargs.get("nproc_per_node", 8)
        nnodes = kwargs.get("nnodes", 0)
        node_rank = kwargs.get("node_rank", 0)
        tensor_model_parallel_size = kwargs.get("tensor_model_parallel_size", 1)
        pipeline_model_parallel_size = kwargs.get("pipeline_model_parallel_size", 1)
        context_parallel_size = kwargs.get("context_parallel_size", 1)
        expert_model_parallel_size = kwargs.get("expert_model_parallel_size", 1)
        output = kwargs.get("output", "./output")
        check_type = kwargs.get("check_type", "all")
        _, conda_activate_cmd = get_conda_envs_info()
        precheck_cmd = [
            "/bin/bash", "-ic",
            f"{conda_activate_cmd} && cd {os.getcwd()} && "
            f"torchrun "
            f"--master_addr='{master_addr}' "
            f"--master_port={master_port} "
            f"--nproc_per_node={nproc_per_node} "
            f"--nnodes={nnodes} "
            f"--node_rank={node_rank} "
            f"{__file__} "
            f"--tensor-model-parallel-size {tensor_model_parallel_size} "
            f"--pipeline-model-parallel-size {pipeline_model_parallel_size} "
            f"--context-parallel-size {context_parallel_size} "
            f"--expert-model-parallel-size {expert_model_parallel_size} "
            f"--output '{output}' "
            f"--check-type '{check_type}' "
            + ("--no-shared-storage " if kwargs.get("no_shared_storage", False) else "")
        ]
        try:
            subprocess.run(precheck_cmd, check=True, capture_output=False, text=True)
        except subprocess.CalledProcessError as e:
            logging.error("Env precheck cmd failed with error: %s", e)
        return

    @staticmethod
    def env_precheck():
        args = parse_args()
        check_type = args.check_type
        if not check_type:
            return
        check_items = CheckItemFactory.get_check_item(check_type)
        for i, check_item in enumerate(check_items):
            check_items[i] = check_item(args)
            check_items[i].collect()
        data_path = os.path.join(args.output, Constant.DATA_DIR)
        if not os.path.exists(data_path):
            os.makedirs(data_path, mode=Constant.DIR_AUTHORITY)
        if args.no_shared_storage and args.nnodes > 1:
            DistributedClusterBase().collect_global_info(data_path, data_path)
            Precheck.extract_data(data_path)
        for check_item in check_items:
            check_item.analyze()
        return

    @staticmethod
    def extract_data(data_path):
        rank_dir_path = os.listdir(data_path)
        for rank_dir_name in rank_dir_path:
            rank_path = os.path.join(data_path, rank_dir_name)
            if not rank_dir_name.startswith("rank") or not os.path.isdir(rank_path):
                continue
            node_dir_path = os.listdir(rank_path)
            for node_dir_name in node_dir_path:
                if not node_dir_name.startswith("node"):
                    continue
                merge_data_path = os.path.join(rank_path, node_dir_name, "merge.zip")
                with tarfile.open(merge_data_path, "r") as tar:
                    tar.extractall(path=data_path)


if __name__ == '__main__':
    Precheck.env_precheck()
