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
import numpy as np
from tqdm import tqdm
import multiprocessing
from multiprocessing import Manager
from mindspore import context
from tqdm import tqdm

from msprobe.core.common.const import Const, CompareConst, MsCompareConst
from msprobe.core.common.file_utils import FileOpen, create_directory, write_csv, load_json
from msprobe.core.common.utils import add_time_as_suffix
from msprobe.mindspore.api_accuracy_checker.api_accuracy_checker import ApiAccuracyChecker, BasicInfoAndStatus
from msprobe.mindspore.api_accuracy_checker.api_info import ApiInfo
from msprobe.mindspore.api_accuracy_checker.api_runner import api_runner, ApiInputAggregation
from msprobe.mindspore.api_accuracy_checker.base_compare_algorithm import compare_algorithms
from msprobe.mindspore.api_accuracy_checker.data_manager import DataManager
from msprobe.mindspore.api_accuracy_checker.multi_data_manager import MultiDataManager
from msprobe.mindspore.api_accuracy_checker.utils import (check_and_get_from_json_dict, global_context,
                                                          trim_output_compute_element_list)
from msprobe.mindspore.common.log import logger
import numpy as np


class MultiApiAccuracyChecker(ApiAccuracyChecker):
    def __init__(self, args):
        # super().__init__(args)  # 调用父类的初始化方法
        # 可以添加 MultiApiAccuracyChecker 特有的属性或方法
        self.api_infos = dict()
        # 使用 Manager 创建共享变量，确保进程间的同步

        self.manager = Manager()
        self.is_first_write = self.manager.Value('b', True)  # 创建共享变量

        # 初始化 DataManager 时传入共享的 is_first_write
        self.multi_data_manager = MultiDataManager(args.out_path, args.result_csv_path, self.is_first_write)

        # self.multi_data_manager = MultiDataManager(args.out_path, args.result_csv_path)  # 在初始化时实例化 DataManager
        self.args = args  # 将 args 保存为类的属性

        print("Device IDs:", args.device_id)

    # def run_and_compare(self):
    #     print("Running on Device IDs:", self.args.device_id)  # 打印设备 ID
    #     # 调用父类的 `run_and_compare` 方法
    #     super().run_and_compare()
    # def run_and_compare(self):
    #     # 重载 `run_and_compare` 方法以支持多 API 的并行处理
    #     for api_name_str, api_info in tqdm(self.api_infos.items()):
    #         if not self.data_manager.is_unique_api(api_name_str):
    #             continue

    #         # 以下内容可以根据需求修改以实现多 API 的并行处理
    #         # 这里我们假设只是调用父类的 `run_and_compare`，在实际使用中可考虑多线程、多进程等方式
    #         super().run_and_compare()  # 调用父类的 `run_and_compare` 方法

    def process_on_device(self, device_id, partitioned_api_infos, index):
        # 设置 MindSpore context 的 device_id
        context.set_context(device_id=device_id)
        print(f"123Running on device {device_id} with process index {index}")

        # 使用 numpy.array_split 来均匀分配任务
        partitioned_api_infos_split = np.array_split(partitioned_api_infos, len(self.args.device_id))

        # 打印分割后的数据，检查是否正确分配
        print(f"Total APIs: {len(partitioned_api_infos)}")
        print(f"Number of partitions: {len(partitioned_api_infos_split)}")
        print(
            f"Current partition for device {device_id}, index {index}: {len(partitioned_api_infos_split[index])} APIs")
        # 统计跳过的任务
        skipped_due_to_non_unique = 0
        skipped_due_to_no_forward = 0
        # 获取当前进程要处理的任务
        current_partition = partitioned_api_infos_split[index]

        successful_tasks = 0
        # 使用 tqdm 进度条，每个进程单独显示
        # with tqdm(total=len(partitioned_api_infos) // len(self.args.device_id), desc=f"Device {device_id}", position=index) as pbar:
        with tqdm(total=len(current_partition), desc=f"Device {device_id}", position=index) as pbar:
            # for idx, (api_name_str, api_info) in enumerate(partitioned_api_infos):
            for idx, (api_name_str, api_info) in enumerate(current_partition):  # 只遍历当前进程分配的任务
                # 打印每个任务的基本信息
                print(
                    f"Processing API: {api_name_str}, Index: {idx} (Total tasks: {len(current_partition)}), Device: {device_id}")

                # if idx % len(self.args.device_id) != index:
                #     continue  # 跳过不属于该进程的工作

                if not self.multi_data_manager.is_unique_api(api_name_str):
                    print(f"API {api_name_str} is not unique, skipping.")
                    skipped_due_to_non_unique += 1
                    pbar.update(1)
                    continue

                if not api_info.check_forward_info():
                    skipped_due_to_no_forward += 1
                    logger.debug(
                        f"api: {api_name_str} is lack of forward information, skipping forward and backward check.")
                    pbar.update(1)
                    continue

                # 执行前向和后向检查
                try:
                    print(f"Executing forward check for {api_name_str}")
                    forward_inputs_aggregation = self.prepare_api_input_aggregation(api_info, Const.FORWARD)
                    forward_output_list = self.run_and_compare_helper(api_info, api_name_str,
                                                                      forward_inputs_aggregation, Const.FORWARD)
                    self.multi_data_manager.record(forward_output_list)
                except Exception as e:
                    logger.warning(f"Error in forward check for {api_name_str}: {e}")

                if api_info.check_backward_info():
                    try:
                        print(f"Executing backward check for {api_name_str}")
                        backward_inputs_aggregation = self.prepare_api_input_aggregation(api_info, Const.BACKWARD)
                        backward_output_list = self.run_and_compare_helper(api_info, api_name_str,
                                                                           backward_inputs_aggregation, Const.BACKWARD)
                        self.multi_data_manager.record(backward_output_list)
                    except Exception as e:
                        logger.warning(f"Error in backward check for {api_name_str}: {e}")

                # 保存结果
                self.multi_data_manager.save_results(api_name_str)
                successful_tasks += 1
                # 更新进度条
                pbar.update(1)
            # 打印统计信息
            print(f"Total skipped due to non-unique API: {skipped_due_to_non_unique}")
            print(f"Total skipped due to lack of forward info: {skipped_due_to_no_forward}")
            print(f"Total successful tasks processed: {successful_tasks}")

    def run_and_compare(self):
        # 获取要使用的设备ID列表
        device_ids = self.args.device_id
        # 初始化计数器
        total_forward_info_count = 0
        total_without_forward_info_count = 0
        # 按设备数划分要处理的 API 项
        partitioned_api_infos = list(self.api_infos.items())
        # 打印 partitioned_api_infos 的内容
        print(f"Original partitioned_api_infos (Total tasks: {len(partitioned_api_infos)}):")
        # for api_name_str, api_info in partitioned_api_infos:
        #     print(f"API Name: {api_name_str}, API Info: {api_info}")
        # # 初始化计数器
        # total_with_forward_info = 0
        # total_without_forward_info = 0

        # # 遍历 partitioned_api_infos，统计有前向信息的任务
        # for api_name_str, api_info in partitioned_api_infos:
        #     if api_info.check_forward_info():
        #         total_with_forward_info += 1  # 统计有前向信息的任务
        #     else:
        #         total_without_forward_info += 1  # 统计没有前向信息的任务

        # # 打印统计结果
        # print(f"Total APIs with forward information: {total_with_forward_info}")
        # print(f"Total APIs without forward information: {total_without_forward_info}")

        # 创建多进程
        processes = []
        for index, device_id in enumerate(device_ids):
            process = multiprocessing.Process(target=self.process_on_device,
                                              args=(device_id, partitioned_api_infos, index))
            processes.append(process)
            process.start()

        # 等待所有进程完成
        for process in processes:
            process.join()


