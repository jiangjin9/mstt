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
import importlib.metadata
import pkg_resources

from msprof_analyze.precheck.env_check.environment_check import SoftwareCheck
from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.common.file import File, FileOpen, FdOpen


class PythonLibraryCheck(SoftwareCheck):
    CHECK_TYPE = "python_lib"

    def __init__(self, args):
        super().__init__(args)
        self.output_path = args.output
        self.nproc_per_node = args.nproc_per_node
        self.world_size = args.world_size
        self.nnodes = args.nnodes
        self.rank = args.rank
        self.node_rank = args.node_rank
        self.local_rank = args.local_rank
        self.no_shared_storage = args.no_shared_storage

        if self.local_rank != 0:
            return
        self.logger = logging.getLogger(f"{self.CHECK_TYPE}_node_{self.rank}")

    @staticmethod
    def analyze(data_path: str, args):
        logger = logging.getLogger(f"{PythonLibraryCheck.CHECK_TYPE}")
        logger.info(f"Start {PythonLibraryCheck.CHECK_TYPE} check analyze.")
        file_path_list = glob.glob(os.path.join(data_path, f"{PythonLibraryCheck.CHECK_TYPE}_*.txt"))
        result_file_path = os.path.join(args.output, f"result_{PythonLibraryCheck.CHECK_TYPE}.txt")
        result_content = ""
        for file_path in file_path_list:
            with FileOpen(file_path, "r") as file:
                result_content += file.file_reader.read() + "\n"
        with FdOpen(result_file_path) as file:
            file.write(result_content)
        logger.info(f"Please find the {PythonLibraryCheck.CHECK_TYPE} checking results in {result_file_path}.")
        logger.info(f"Finish {PythonLibraryCheck.CHECK_TYPE} check analyze.")

    def collect(self, data_path: str):
        if self.local_rank != 0:
            return
        self.logger.info(f"NODE_RANK {self.node_rank} start {self.CHECK_TYPE} check collect.")
        target_libraries = self.__get_target_libraries()
        env_libraries = self.__get_env_libraries()
        missing_or_different = self.__check_env_libraries(target_libraries, env_libraries)
        self.__log_result(missing_or_different, data_path)
        self.logger.info(f"NODE_RANK {self.node_rank} finish {self.CHECK_TYPE} check collect.")

    def __get_target_libraries(self):
        current_directory = os.path.dirname(os.path.abspath(__file__))
        requirements_file_path = os.path.join(current_directory, Constant.TARGET_LIBRARY_FILE_PATH)
        target_libs = {}
        with FileOpen(requirements_file_path) as file:
            if not file.file_reader:
                return {}
            for line in file.file_reader:
                line = line.strip()
                if line and not line.startswith('#'):
                    try:
                        lib = pkg_resources.Requirement.parse(line)
                        target_libs[lib.project_name] = lib.specifier
                    except ValueError:
                        self.logger.warning(f"Skipping invalid line: {line}")
        return target_libs

    def __get_env_libraries(self):
        env_libs = {}
    
        for package in importlib.metadata.distributions():
            env_libs[package.metadata['Name']] = package.version
        return env_libs
    

    def __check_env_libraries(self, target_libraries, env_libraries):
        missing_or_mismatched = []

        for lib_name, specifier in target_libraries.items():
            if lib_name in env_libraries:
                installed_version = env_libraries[lib_name]
                if specifier and not specifier.contains(installed_version):
                    missing_or_mismatched.append(f"Third-party libraries '{lib_name}' version mismatch, "
                                                 f"expected '{specifier}', got '{installed_version}'.")
            else:
                missing_or_mismatched.append(f"Third-party libraries '{lib_name}' missing, "
                                             f"expected version: '{specifier}'.")
        return missing_or_mismatched

    def __log_result(self, missing_or_mismatched, data_path):
        data_file_path = os.path.join(data_path, f"{self.CHECK_TYPE}_{self.node_rank}.txt")
        File.create_file(data_file_path)
        with FdOpen(data_file_path) as file:
            file.write(f"NODE_RANK {self.node_rank} checking Python libraries result:\n")
            if missing_or_mismatched:
                file.write(f"Missing or version-mismatched Python libraries.\n")
                for item in missing_or_mismatched:
                    file.write(item + "\n")
            else:
                file.write(f"All required Python libraries are present and have the correct versions.\n")


if __name__ == '__main__':
    python_library_check = PythonLibraryCheck()
    python_library_check.check()
