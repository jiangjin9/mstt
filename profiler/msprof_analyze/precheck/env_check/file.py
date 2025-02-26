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
import os
import logging

from constant import Constant

logger = logging.getLogger()


def check_path_valid(path: str, max_size: int = Constant.MAX_READ_FILE_BYTES) -> bool:
    """
    检查给定的文件路径是否有效。
    """
    if not path:
        logger.error("The path is empty. Please enter a valid path.")
        return False
    if not os.path.isfile(path):
        logger.error(f"The path \"{path}\" is not a file. Please check the path.")
        return False
    if os.path.islink(path):
        logger.error(f"The path \"{path}\" is link. Please check the path.")
        return False
    if os.path.getsize(path) > max_size:
        logger.error(f"The path \"{path}\" is too large to read. Please check the path.")
        return False
    return True

def create_file(file_path):
    """
    根据提供的路径创建一个文件，覆盖原有文件。如果目录不存在，则先创建目录。
    """
    directory = os.path.dirname(file_path)
    if not os.path.exists(directory):
        os.makedirs(directory, mode=Constant.DIR_AUTHORITY)
    try:
        with open(file_path, 'w') as file:
            os.chmod(file_path, Constant.File_AUTHORITY)
    except Exception as e:
        logger.error(f"Failed to create file: {e}")

class File:
    """
    open的安全文件操作类，使用with语句进行上下文管理
    """
    def __init__(self, file_path: str, mode: str = "r", max_size: int = Constant.MAX_READ_FILE_BYTES):
        self.file_path = file_path
        self.mode = mode
        self.max_size = max_size
        self.file_handler = None

    def __enter__(self: any) -> any:
        if not check_path_valid(self.file_path, max_size=self.max_size):
            return None
        self.file_handler = open(self.file_path, self.mode, encoding='utf-8')
        return self.file_handler

    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.file_handler:
            self.file_handler.close()

class FileReader(File):
    """
    读取文件内容的类，使用with语句进行上下文管理
    """
    def __init__(self, file_path: str, max_size: int = Constant.MAX_READ_FILE_BYTES):
        super().__init__(file_path, mode="r", max_size=max_size)

    def __enter__(self):
        if not os.access(self.file_path, os.R_OK):
            logger.error(f"The path \"{self.file_path}\" does not have permission to read. ")
            return None
        self.file_handler = super().__enter__()
        return self.file_handler

class FileWriter(File):
    """
    写入文件内容的类，使用with语句进行上下文管理
    """
    def __init__(self, file_path: str, max_size: int = Constant.MAX_WRITE_FILE_BYTES):
        super().__init__(file_path, mode="w", max_size=max_size)

    def __enter__(self):
        if not os.access(self.file_path, os.W_OK):
            logger.error(f"The path \"{self.file_path}\" does not have permission to write. ")
            return None
        self.file_handler = super().__enter__()
        return self.file_handler


