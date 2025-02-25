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
import yaml
import logging

from environment_check import SoftwareCheck
from constant import Constant
from utils import SafeOpen, create_file


class EnvironmentVariableCheck(SoftwareCheck):
    CHECK_TYPE = "env_variable"

    def __init__(self, args):
        super().__init__(args)
        self.output_path = args.get("output", "./")
        self.rank = args.get("rank", 0)
        log_file_path = os.path.join(self.output_path, f"data/{self.CHECK_TYPE}_{self.rank}.log")

        create_file(log_file_path)
        file_handler = logging.FileHandler(log_file_path)
        self.logger = logging.getLogger()
        self.logger.addHandler(file_handler)
        
    def check(self):
        target_variables = self.__get_target_variables()
        env_variables = self.__get_env_variables()
        missing_or_mismatched = self.__check_env_variables(target_variables, env_variables)
        self.__print_result(missing_or_mismatched)

    def __get_target_variables(self):
        variables_file_path = os.path.abspath(Constant.TARGET_VARIABLE_FILE_PATH)
        with SafeOpen(variables_file_path, "r") as file:
            if not file:
                return {}
            try:
                res = yaml.safe_load(file)
            except yaml.YAMLError as e:
                self.logger.error(f"Error when loading target variables: {e}")
        return res if res is not None else {}

    def __get_env_variables(self):
        res = {key: os.getenv(key) for key in os.environ}
        return res

    def __check_env_variables(self, target_variables, env_variables):
        missing_or_mismatched = []

        for key, value in target_variables.items():
            if key not in env_variables:
                missing_or_mismatched.append(f"Environment variables '{key}' missing, expected '{value}'," 
                                             f"or check if it's default value.")
            elif env_variables[key] != value:
                missing_or_mismatched.append(
                    f"Environment variables '{key}' value mismatch, expected value: '{value}', got value: '{env_variables[key]}'.")

        return missing_or_mismatched

    def __print_result(self, missing_or_mismatched):
        if missing_or_mismatched:
            self.logger.warning("Missing or different environment variables:")
            for item in missing_or_mismatched:
                self.logger.warning(item)
        else:
            self.logger.info("All required environment variables are present and have the correct values.")


if __name__ == "__main__":
    checker = EnvironmentVariableCheck()
    checker.check()
