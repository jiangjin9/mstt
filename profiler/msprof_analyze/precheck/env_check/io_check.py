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
import time
import logging
import shutil
import json
import numpy as np
from msprof_analyze.precheck.env_check.environment_check import HardwareCheck
from msprof_analyze.precheck.common.file import File, FileOpen, FdOpen


class IOCheck(HardwareCheck):
    CHECK_TYPE = "io"

    def __init__(self, args):
        super().__init__(args)
        self.global_worker_id = os.getenv("GROUP_RANK")
        self.local_rank = os.getenv("LOCAL_RANK")
        self.output = args.output
        self.tmp_work_dir = '/tmp/data_file'
        self.results = {self.global_worker_id: {
                            'ckpt_read': [],
                            'log_read': [],
                            'ckpt_write': [],
                            'log_write': [],
                        }
                    }

    @staticmethod
    def analyze(data_path, **kwargs):
        """
        遍历指定路径下的所有JSON文件，并获取指定键对应的value，并将结果保存到指定的文件中
        """
        if int(os.getenv("RANK")) != 0:
            return
        data_to_merge = {}

        # 遍历指定路径下的所有JSON文件
        def get_json_files(data_path):
            for root, _, files in os.walk(data_path):
                for file in files:
                    if file.endswith('.json'):
                        yield os.path.join(root, file)
        files_dir = get_json_files(data_path)
        for file_path in files_dir:
            try:
                with FileOpen(file_path, "r") as file:
                    file_data = json.load(file)
                    for key, value in file_data.items():
                        if key in data_to_merge and isinstance(value, dict):
                            for k, v in value.items():
                                data_to_merge[key][k].extend(v)
                        else:
                            data_to_merge[key] = value
            except FileNotFoundError:
                logging.error(f"文件 {file_path} 未找到。")
            except json.JSONDecodeError:
                logging.error(f"文件 {file_path} 不是有效的 JSON 文件。")
        
        def process_dict(data):
            """处理字典数据"""
            if data is None:
                return None
            for key, value in data.items():
                if isinstance(value, dict):
                    data[key] = process_dict(value)
                else:
                    try:
                        if len(value) > 0:
                            data[key] = sum(value) / len(value)
                        else:
                            data[key] = None
                    except TypeError:
                        data[key] = value
            return data
    
        data_to_merge = process_dict(data_to_merge)
        with FdOpen(os.path.join(kwargs.get('output', 'final.json')), 'w') as f:
            json.dump(data_to_merge, f, indent=4)

    def generate_log_message(self, index):
        """生成日志消息"""
        return (f"this is the create txt file for IO check in cluster, you can ignore this information "
                f"and check the result in another file [{time.strftime('%Y-%m-%d %H:%M:%S')}] "
                f"这是第 {index + 1} 条日志信息。\n")

    def get_file_path(self, index, file_type):
        """生成文件路径"""
        if file_type == "txt":
            return os.path.join(self.tmp_work_dir, 
                                f'worker_{self.global_worker_id}_data_{index}.txt')
        elif file_type == "npy":
            return os.path.join(self.tmp_work_dir, 
                                f'worker_{self.global_worker_id}_data_{index}.npy')
        else:
            raise ValueError(f"file type {file_type} is not included in the list [txt, npy]")
    
    def generate_random_weights(self, shape=(4, 2048, 4096)):
        """生成随机权重"""
        return np.random.randn(*shape).astype(np.float32)

    def save_data(self, index, data, file_type='npy'):
        if file_type == 'txt':
            file_path = os.path.join(self.tmp_work_dir, f'worker_{self.global_worker_id}_data_{index}.txt')
            with FdOpen(file_path, 'w') as f:
                f.write(str(data))
        elif file_type == 'npy':
            file_path = os.path.join(self.tmp_work_dir, f'worker_{self.global_worker_id}_data_{index}.npy')
            np.save(file_path, data)
        else:
            raise ValueError(f"file type {file_type} is not included in the list [txt, npy]")
        
    def is_local_rank_zero(self):
        """检查本地排名是否为 0"""
        return self.local_rank is not None and int(self.local_rank) == 0

    def calculate_speed(self, start_time, end_time, data_size):
        """计算读写速度"""
        elapsed_time = end_time - start_time
        return data_size / elapsed_time / (1024 ** 2)

    def generate_file_like_log(self, iteration: int = 10000, scaler: int = 100):
        """生成数据文件并计算写入速度"""
        index = self.local_rank
        file_path = self.get_file_path(index, file_type='txt')
        start_time = time.time()
        total_data_size = 0

        with FdOpen(file_path, 'w', encoding='utf-8') as file:
            for i in range(iteration):
                log_message = self.generate_log_message(i) * scaler
                file.write(log_message)
                file.flush()
                total_data_size += len(log_message)
        end_time = time.time()
        write_speed = self.calculate_speed(start_time, end_time, total_data_size)
        self.results[self.global_worker_id]['log_write'].append(write_speed)
        return file_path

    def read_file_like_log(self, file_path=None):
        """读取单个文件并计算读取速度"""
        if file_path is None:
            file_path = self.get_file_path(self.local_rank, file_type='txt')
        try:
            start_time = time.time()
            data = ""
            with FileOpen(file_path, 'r', encoding='utf-8') as file:
                for line in file:
                    data += line
            end_time = time.time()
            data_size = len(data.encode('utf-8'))
            read_speed = self.calculate_speed(start_time, end_time, data_size)
            self.results[self.global_worker_id]['log_read'].append(read_speed)
            return data
        except FileNotFoundError:
            logging.error(f"File {file_path} not found.")
        except UnicodeDecodeError:
            logging.error(f"Error decoding {file_path} as UTF-8.")
        except Exception as e:
            logging.error(f"Unexpected error reading {file_path}: {e}")
        return None

    def generate_file_like_ckpt(self):
        """生成大数据文件并计算写入速度"""
        index = self.local_rank
        file_path = self.get_file_path(index, file_type='npy')
        weight = self.generate_random_weights()
        total_data_size = weight.size * weight.itemsize
        start_time = time.time()
        with FdOpen(file_path, 'wb') as file:
            np.save(file, weight)
        end_time = time.time()
        write_speed = self.calculate_speed(start_time, end_time, total_data_size)
        self.results[self.global_worker_id]['ckpt_write'].append(write_speed)
        return file_path

    def read_file_like_ckpt(self, file_path=None):
        """读取大的单个文件并计算读取速度"""
        if file_path is None:
            file_path = self.get_file_path(self.local_rank, file_type='npy')
        try:
            start_time = time.time()
            with FileOpen(file_path, 'r') as f:
                data = np.load(f)
                end_time = time.time()
                data_size = data.nbytes
            read_speed = self.calculate_speed(start_time, end_time, data_size)
            self.results[self.global_worker_id]['ckpt_read'].append(read_speed)
            return data
        except FileNotFoundError:
            logging.error(f"File {file_path} not found.")
        except UnicodeDecodeError:
            logging.error(f"Error decoding {file_path} as UTF-8.")
        except Exception as e:
            logging.error(f"Unexpected error reading {file_path}: {e}")
        return None

    def clean_cache_file(self, file_type=None):
        """执行完删除缓存文件，避免磁盘空间不足"""
        if file_type == 'txt':
            file_path = self.get_file_path(self.local_rank, file_type='txt')
        elif file_type == 'npy':
            file_path = self.get_file_path(self.local_rank, file_type='npy')
        else:
            raise ValueError(f"no such file type {file_type} could be clean" 
                             f"since cache file loaded temperaly")
        try:
            os.remove(file_path)
        except FileNotFoundError:
            logging.error(f"File {file_path} not found, cannot remove.")
        except PermissionError:
            logging.error(f"Permission denied when trying to remove {file_path}.")
        except Exception as e:
            logging.error(f"Unexpected error removing {file_path}: {e}")
    
    def collect(self, data_path):
        """模拟IO操作，收集结果"""
        logging.info("======Statrting IO operation...")
        logging.info("=====Starting log file...")
        try:
            log_file_path = self.generate_file_like_log()
            self.read_file_like_log(log_file_path)
        except Exception as e:
            logging.error(f"Error reading log file: {e}")
        logging.info("=====Starting file operation...")
        try:
            ckpt_file_path = self.generate_file_like_ckpt()
            self.read_file_like_ckpt(ckpt_file_path)
        except Exception as e:
            logging.error(f"Error reading checkpoint file: {e}")
        logging.info("======Finished operation finished")
        """生成临时结果用于分析"""
        file_name = os.path.join(data_path, f"worker_{self.global_worker_id}_{self.local_rank}.json")
        try:
            with FdOpen(file_name, 'w') as f:
                json.dump(self.results, f, indent=4)
            logging.info(f"Results have been saved to {data_path}")
        except Exception as e:
            logging.error(f"Error saving results to {data_path}: {e}")
        self.clean_cache_file('npy')
        self.clean_cache_file('txt')
    


if __name__ == "__main__":
    io = IOCheck()
    io.generate_file_like_log()
    io.read_file_like_log()
    io.generate_file_like_ckpt()
    io.read_file_like_ckpt()
    io.clean_cache_file('txt')
    io.clean_cache_file('npy')
    io.collect()
    io.analyze('./tmp_result/')
    io.clean_cache_file('npy')