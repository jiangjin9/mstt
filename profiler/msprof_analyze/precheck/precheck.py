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
import subprocess

from msprof_analyze.precheck.runner.__main__ import get_conda_envs_info
from msprof_analyze.precheck.arguments import parse_args
from msprof_analyze.precheck.env_check.check_item_factory import CheckItemFactory
from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.precheck_analyze import PrecheckAnalyze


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
        conda_env, conda_activate_cmd = get_conda_envs_info()
        conda_cmd = []
        if conda_env:
            conda_cmd = ["conda", "run", "-n", conda_env]
        precheck_cmd = conda_cmd + [
            "torchrun",
            "--master_addr", master_addr,
            "--master_port", str(master_port),
            "--nproc_per_node", str(nproc_per_node),
            "--nnodes", str(nnodes),
            "--node_rank", str(node_rank),
            __file__,
            "--tensor-model-parallel-size", str(tensor_model_parallel_size),
            "--pipeline-model-parallel-size", str(pipeline_model_parallel_size),
            "--context-parallel-size", str(context_parallel_size),
            "--expert-model-parallel-size", str(expert_model_parallel_size),
            "--output", output,
            "--check-type", check_type,
            "--no-shared-storage" if kwargs.get("no_shared_storage", False) else "",
        ]
        try:
            subprocess.run(precheck_cmd, check=True, capture_output=False, text=True)
        except subprocess.CalledProcessError as e:
            logging.error("Env precheck cmd failed with error: %s", e)
        args = type('Args', (), kwargs)
        PrecheckAnalyze.analyze(args)

    @staticmethod
    def env_precheck():
        args = parse_args()
        check_type = args.check_type
        if not check_type:
            return
        data_path = os.path.join(args.output, Constant.DATA_DIR)
        if not os.path.exists(data_path):
            os.makedirs(data_path, mode=Constant.DIR_AUTHORITY)
        check_items = CheckItemFactory.get_check_item(check_type)
        for i, check_item in enumerate(check_items):
            check_items[i] = check_item(args)
            check_items[i].collect(data_path)


if __name__ == '__main__':
    Precheck.env_precheck()
