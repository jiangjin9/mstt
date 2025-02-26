# Copyright (c) 2024, Huawei Technologies Co., Ltd.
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

class Constant(object):
    # Max path size
    MAX_PATH_SIZE = 255
    
    # Input file size limit 64 KB
    MAX_READ_FILE_BYTES = 64 * 1024
    MAX_WRITE_FILE_BYTES = 64 * 1024

    # Athority of directory and file
    DIR_AUTHORITY = 0o750
    File_AUTHORITY = 0o640

    # Target config file path
    TARGET_VARIABLE_FILE_PATH = "./target_config/target_env_variables.yaml"
    TARGET_LIBRARY_FILE_PATH = './target_config/target_requirements.txt'
