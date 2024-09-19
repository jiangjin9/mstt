# Copyright (c) 2024 Huawei Technologies Co., Ltd
# All rights reserved.
#
# Licensed under the BSD 3-Clause License  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# https://opensource.org/licenses/BSD-3-Clause
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import csv
import os
import sys
import logging
from datetime import datetime
from datetime import timezone
from common.constant import Constant
current_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.append(os.path.join(current_path, '..' ))
from prof_common.path_manager import PathManager

def setup_logging():
    logging.basicConfig(level=logging.INFO,format='%(asctime)s-[%(levelname)s]-%(message)s')

def create_csv_writer(csv_file_path: str, headers: list, data: list):
    PathManager.check_path_writeable(os.path.dirname(csv_file_path))
    with FdOpen(csv_file_path, newline='', operate = 'a') as _csv_file:
        writer = csv.writer(_csv_file)
        if headers:
            writer.writerow(headers)
        slice_count = len(data) // Constant.CHUNK_SIZE
        for index in range(slice_count):
            writer.writerows(data[index * Constant.CHUNK_SIZE:(index + 1) * Constant.CHUNK_SIZE])
        writer.writerows(data[slice_count * Constant.CHUNK_SIZE:])
        
def get_current_time_str() -> str:
    utc_time = datetime.now(tz=timezone.utc)
    current_time = utc_time.replace(tzinfo=timezone.utc).astimezone(tz=None)
    return current_time.strftime("%Y%m%d%H%M%S")

class FdOpen:
    def __init__(self: any, file_path: str, flags: int = Constant.WRITE_FLAGS, mode: int = Constant.WRITE_MODES, operate: str = 'w', newline: str = None) -> None:
        self.file_path = file_path
        self.flags = flags
        self.mode = mode
        self.operate = operate
        self.newline = newline
        self.fd = None
        self.file_open = None
    
    def __enter__(self: any) -> any:
        self.fd = os.open(self.file_path, self.flags, self.mode)
        if self.newline is None:
            self.file_open = os.fdopen(self.fd, self.operate)
        else:
            self.file_open = os.fdopen(self.fd, self.operate, newline=self.newline)
        return self.file_open
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.file_open:
            self.file_open.close()
        elif self.fd:
            os.close(self.fd)