# Copyright (c) 2023, Huawei Technologies Co., Ltd.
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
import glob
import csv
import sys
from pathlib import Path

sys.path.append("/")
from profiler.msprof_analyze.tinker.utils.utils import project_root

ST_DATA_PATH = os.getenv("MSTT_PROFILER_ST_DATA_PATH",
                         "/home/dcs-50/smoke_project_for_msprof_analyze/mstt_profiler/st_data/tinker_data")


def _count_csv_files(directory):
    """
    获取文件夹中除去以node.csv为结尾的.csv文件个数
    Returns:
    """
    csv_files = glob.glob(os.path.join(directory, '*.csv'))
    node_files = glob.glob(os.path.join(directory, '*node.csv'))
    return len(csv_files) - len(node_files)


def _write_csv_data(folder_path1, folder_path2, op_file_path):
    """
    写入csv数据
    Returns:
    """
    # 获取两个文件夹中除去以node.csv为结尾的.csv文件个数
    folder1_count = _count_csv_files(folder_path1)
    folder2_count = _count_csv_files(folder_path2)

    # 获取两个文件夹中相同名称的.csv文件路径，排序增加可读性
    files1 = set(file for file in os.listdir(folder_path1) if file.endswith('.csv'))
    files2 = set(file for file in os.listdir(folder_path2) if file.endswith('.csv'))
    common_files = files1.intersection(files2)
    miss_files = sorted(files1 - common_files)
    common_files = sorted(common_files)

    # 写入.csv文件生成个数、相同名称个数、标准生成个数、缺失的profiled数据
    with open(op_file_path, 'a', newline='') as output_file:
        output_writer = csv.writer(output_file)
        output_writer.writerow(['文件生成个数', '相同名称个数', '标准生成个数'])
        output_writer.writerow([folder2_count, len(common_files), folder1_count])
        output_writer.writerow([])
        output_writer.writerow(['缺失的profiled'])
        for file_name in miss_files:
            output_writer.writerow([file_name[:-4]])
        output_writer.writerow([])
        output_writer.writerow(['相同的profiled'])

    # 遍历相同的csv文件，对比每一项内容的差值
    for file_name in common_files:
        file_path1 = os.path.join(folder_path1, file_name)
        file_path2 = os.path.join(folder_path2, file_name)

        with open(file_path1, 'r') as f1, open(file_path2, 'r') as f2, open(op_file_path, 'a',
                                                                            newline='') as output_file:
            input_file_reader1 = csv.reader(f1)
            input_file_reader2 = csv.reader(f2)
            output_writer = csv.writer(output_file)

            # 读取第一行并跳过
            header1 = next(input_file_reader1)
            next(input_file_reader2)

            # 写入并行特征及两个新表头
            output_writer.writerow([file_name[:-4]] + [''] * 9 + ['标准数据'] + [''] * 9 + ['待测数据'])

            # 写入原先第一行的表头
            table_head = [header1[0]] + header1[1:] + ['']
            output_writer.writerow(table_head * 3)

            # 计算每一行内容的差值比率或绝对差值，将其与标准数据、原始数据一同写入
            for row1, row2 in zip(input_file_reader1, input_file_reader2):
                diff_row = [row1[0]]
                for i in range(1, len(row1)):
                    if float(row1[i]) != 0:
                        comparison_value = (float(row1[i]) - float(row2[i])) / float(row1[i])
                        diff_row.append(f"{comparison_value * 100:.2f}%")
                    elif float(row2[i]) != 0:
                        diff_row.append(float(row1[i]) - float(row2[i]))
                    else:
                        diff_row.append(f"{0:.2f}%")
                output_writer.writerow(diff_row + [''] + row1 + [''] + row2)

            # 写入空行，方便表格的查看
            output_writer.writerow([])


def main(model_name, model_size, profiler_data_path):
    """对比不同文件夹下csv的个数、相同个数、相同参数数值之间的差值，并写入新的csv文件中"""
    # 对比文件夹路径
    standard_path = os.path.join(ST_DATA_PATH, 'standard_profiled_data/' + model_name + '-' + model_size)

    # 定义输出文件的路径，若已有文件则删除
    output_file_path = os.path.join(profiler_data_path, 'comparison_value.csv')
    if Path(output_file_path).exists():
        os.remove(output_file_path)

    # 创建输出文件
    Path(output_file_path).parent.mkdir(parents=True, exist_ok=True)

    # 写入数据
    _write_csv_data(standard_path, profiler_data_path, output_file_path)


if __name__ == '__main__':
    # 三个参数：模型名、参数大小、要进行对比的profiled_data的路径
    main(sys.argv[1], sys.argv[2], sys.argv[3])
