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
import glob
import os
import logging
import time

import yaml

from msprof_analyze.precheck.distributed_cluster.distributed_cluster_base import DistributedClusterBase
from msprof_analyze.precheck.env_check.environment_check import SoftwareCheck
from msprof_analyze.precheck.env_check.utils.constant import Constant
from msprof_analyze.precheck.env_check.utils.file import File, FileOpen, FdOpen


class EnvironmentVariableCheck(SoftwareCheck):
    CHECK_TYPE = "env_variable"

    def __init__(self, args):
        super().__init__(args)
        self.output_path = args.output
        self.nproc_per_node = args.nproc_per_node
        self.world_size = args.world_size
        self.nnodes = args.world_size / self.nproc_per_node
        self.rank = args.rank
        self.node_rank = args.node_rank
        self.local_rank = args.local_rank
        self.no_shared_storage = args.no_shared_storage

        if self.local_rank == 0:
            self.data_file_path = os.path.join(self.output_path, f"data/{self.CHECK_TYPE}_{self.node_rank}.txt")
            File.create_file(self.data_file_path)
            self.logger = logging.getLogger(f"{self.CHECK_TYPE}_{self.node_rank}")
        
    def check(self):
        if self.local_rank == 0:
            target_variables = self.__get_target_variables()
            env_variables = self.__get_env_variables()
            mismatched = self.__check_env_variables(target_variables, env_variables)
            self.__log_result(mismatched)

    def __get_target_variables(self):
        current_directory = os.path.dirname(os.path.abspath(__file__))
        variables_file_path = os.path.join(current_directory, Constant.TARGET_VARIABLE_FILE_PATH)
        res = {}
        with FileOpen(variables_file_path) as file:
            if not file.file_reader:
                return {}
            try:
                res = yaml.safe_load(file.file_reader)
            except yaml.YAMLError as e:
                self.logger.error(f"Error when loading target variables: {e}")
        return res

    def __get_env_variables(self):
        res = {key: os.getenv(key) for key in os.environ}
        return res

    def __check_env_variables(self, target_variables, env_variables):
        mismatched = []

        for target_key, target_value in target_variables.items():
            env_value = env_variables.get(target_key, "")
            if env_value != target_value:
                mismatched.append(f"Environment variables '{target_key}' value mismatch, "
                                  f"expected value: '{target_value}', got value: '{env_value}'.")

        return mismatched

    def __log_result(self, mismatched):
        with FdOpen(self.data_file_path) as file:
            file.write(f"NODE_RANK {self.node_rank} checking environment variables result:\n")
            if mismatched:
                file.write(f"Missing or different environment variables:\n")
                for item in mismatched:
                    file.write(item + "\n")
            else:
                file.write(f"All required environment variables are present and have the correct values.\n")
        self.logger.info(f"NODE_RANK {self.node_rank} finished checking environment variables.")
        
        # collect and print global info
        env = DistributedClusterBase()
        if self.no_shared_storage:
            env.collect_global_info(self.data_file_path, self.data_file_path)

        if self.rank == 0:
            file_path_list = glob.glob(os.path.join(self.output_path, f"data/{self.CHECK_TYPE}_*.txt"))
            while len(file_path_list) < self.nnodes:
                self.logger.info(f"Waiting for other nodes to finish checking Python libraries.")
                file_path_list = glob.glob(os.path.join(self.output_path, f"data/{self.CHECK_TYPE}_*.txt"))
                time.sleep(10)
            
            for file_path in file_path_list:
                with FileOpen(file_path, "r") as file:
                    self.logger.warning(file.file_reader.read())


if __name__ == "__main__":
    checker = EnvironmentVariableCheck()
    checker.check()
