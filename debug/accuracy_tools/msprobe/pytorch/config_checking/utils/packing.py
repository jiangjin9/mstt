# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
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
import zipfile
import hashlib
import multiprocessing

from msprobe.pytorch.config_checking.utils.hash import string_hash
from msprobe.pytorch.config_checking.utils.utils import config_checking_print


proc_lock = multiprocessing.Lock()


def add_file_to_zip(zip_file_path, file_path, arc_path=None):
    """
    Add a file to a ZIP archive.

    :param zip_file_path: Path to the ZIP archive
    :param file_path: Path to the file to add
    :param arc_path: Optional path inside the ZIP archive where the file should be added
    """
    proc_lock.acquire()
    with zipfile.ZipFile(zip_file_path, 'a') as zip_file:
        zip_file.write(file_path, arc_path)
    proc_lock.release()


def create_file_in_zip(zip_file_path, file_name, content):
    """
    Create a file with content inside a ZIP archive.

    :param zip_file_path: Path to the ZIP archive
    :param file_name: Name of the file to create
    :param content: Content to write to the file
    """
    proc_lock.acquire()
    with zipfile.ZipFile(zip_file_path, 'a') as zip_file:
        zip_info = zipfile.ZipInfo(file_name)
        zip_info.compress_type = zipfile.ZIP_DEFLATED
        zip_file.writestr(zip_info, content)
    proc_lock.release()


def extract_zip(zip_file_path, extract_dir):
    """
    Extract the contents of a ZIP archive to a specified directory.

    :param zip_file_path: Path to the ZIP archive
    :param extract_dir: Directory to extract the contents to
    """
    with zipfile.ZipFile(zip_file_path, 'r') as zip_file:
        zip_file.extractall(extract_dir)


class DirPacker:
    def __init__(self, root_dir, zip_file, result_dirname):
        self.root_dir = root_dir
        self.zip_file = zip_file
        self.result_dirname = result_dirname
        self.zip_handler = zipfile.ZipFile(zip_file, 'a')
        self.parse_directory()
        self.close_zip()

    def parse_directory(self):
        for root, _, files in os.walk(self.root_dir):
            for file in files:
                file_path = os.path.join(root, file)
                rel_path = os.path.relpath(file_path, self.root_dir)
                if any(part.startswith('.') or part.startswith('__') for part in rel_path.split(os.sep)):
                    continue  # skip hidden file
                file_size = os.path.getsize(file_path)
                try:
                    if file_size < 10 * 1024 * 1024:  # 10MB
                        self.add_file_to_zip(file_path)
                    else:
                        self.add_hash_file_to_zip(file_path)
                except Exception as e:
                    config_checking_print(f"add file {file_path} to zip error")
                    raise e

    def add_file_to_zip(self, file_path):
        rel_path = os.path.relpath(file_path, self.root_dir)
        target_file_path = os.path.join(self.result_dirname, rel_path)
        self.zip_handler.write(file_path, target_file_path)

    def add_hash_file_to_zip(self, file_path):
        rel_path = os.path.relpath(file_path, self.root_dir)
        hash_file_path = f"{rel_path}.hash"
        target_file_path = os.path.join(self.result_dirname, hash_file_path)
        with open(file_path, 'rb') as f:
            file_hash = string_hash(f.read())

        zip_info = zipfile.ZipInfo(target_file_path)
        self.zip_handler.writestr(zip_info, file_hash)

    def close_zip(self):
        self.zip_handler.close()
