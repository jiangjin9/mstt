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

import unittest
import sys
import os
import csv
import shutil

from profiler.msprof_analyze.test.st.tinker import profiled_data_comparison
from profiler.msprof_analyze.tinker.utils.config import parse_args
from profiler.msprof_analyze.tinker.utils.utils import project_root
from profiler.msprof_analyze.tinker.profiler import profile_space
from profiler.msprof_analyze.tinker.profiler import gen_model_structure



ST_DATA_PATH = os.getenv("MSTT_PROFILER_ST_DATA_PATH",
                         "/home/dcs-50/smoke_project_for_msprof_analyze/mstt_profiler/st_data/tinker_data")
PROFILE_DATA_PATH = os.path.join(ST_DATA_PATH, "test_profiled_data")


def clear_test_data(test_save_path):
    """清空过往测试数据"""
    if os.path.exists(test_save_path):
        shutil.rmtree(test_save_path)


def is_value_numeric(content_str):
    """判断值是否为数字"""
    try:
        float(content_str)
        return True
    except ValueError:
        return False


class BaseTestCase(unittest.TestCase):
    def validate_comparison_values(self, model_name, reader):
        """验证比较值是否在允许的范围内"""
        parallel_feature = ''
        model_table_header = []
        for row in reader:
            if len(row) < 9:
                continue
            if row[0].startswith(model_name):
                parallel_feature = row[0]
            if row[0].startswith("block_name"):
                model_table_header = row[:9]
            for index, fruit in enumerate(row):
                if fruit.endswith('%'):
                    num_value = float(fruit[:-1])
                    self.assertTrue(abs(num_value) <= 10,
                                    f'并行特征为{parallel_feature}, {row[0]}的{model_table_header[index]}值的差值为{fruit}')
                elif is_value_numeric(fruit):
                    self.assertTrue((index == 7 or index == 8) and abs(float(fruit)) <= 40,
                                    f'并行特征为{parallel_feature}, {row[0]}的{model_table_header[index]}值的差值为{fruit}')


class TestSectionProfilerSpace(BaseTestCase):
    @classmethod
    def setUpClass(cls):
        clear_test_data(PROFILE_DATA_PATH)

    def section_csv_value_difference(self, model_name, model_size):
        """部分测试，验证比较值是否在允许的范围内"""
        sys.argv = ['gen_model_structure', '-m', model_name, '-s', model_size,
                    '-v', 'modellink-1.1', '-d', PROFILE_DATA_PATH, '-o']
        gen_model_structure.main()
        sys.argv.clear()
        sys.argv = ['profile_space', model_name, model_size, '--tp', '4', '--save-path', PROFILE_DATA_PATH]
        profile_path = profile_space.run(parse_args())
        comparison_file = os.path.join(ST_DATA_PATH, 'comparison_value.csv')
        profiled_data_comparison.main(model_name, model_size, profile_path)
        with open(comparison_file, newline='') as csvfile:
            reader = csv.reader(csvfile)
            self.validate_comparison_values(model_name, reader)

    def test_qwen15_32b_csv_value_difference(self):
        """测试qwen15-32B"""
        self.section_csv_value_difference('qwen15', '32b')

    def test_qwen15_7b_csv_value_difference(self):
        """测试qwen15-7B"""
        self.section_csv_value_difference('qwen15', '7b')

    def test_codellama_34b_csv_value_difference(self):
        """测试codellama-34B"""
        self.section_csv_value_difference('codellama', '34b')

    def test_chatglm3_6b_csv_value_difference(self):
        """测试chatglm3-6B"""
        self.section_csv_value_difference('chatglm3', '6b')


class TestProfilerSpace(BaseTestCase):
    @classmethod
    def setUpClass(cls):
        clear_test_data(PROFILE_DATA_PATH)
        cls.standard_path = os.path.join(ST_DATA_PATH, "standard_profiled_data")
        cls.comparison_paths = []
        cls.standard_names = []
        for standard_name in os.listdir(cls.standard_path):
            if '-' not in standard_name:
                continue
            if os.path.isdir(os.path.join(cls.standard_path, standard_name)):
                cls.standard_names.append(standard_name)
                model_parameters = standard_name.split('-')
                sys.argv = ['gen_model_structure', '-m', model_parameters[0], '-s', model_parameters[1],
                            '-v', 'modellink-1.1', '-d', PROFILE_DATA_PATH, '-o']
                gen_model_structure.main()
                sys.argv.clear()
                sys.argv = ['profile_space', model_parameters[0], model_parameters[1], '--save-path',
                            PROFILE_DATA_PATH]
                profile_path = profile_space.run(parse_args())
                cls.comparison_paths.append(os.path.join(profile_path, 'comparison_value.csv'))
                profiled_data_comparison.main(model_parameters[0], model_parameters[1], profile_path)

    def test_csv_num_same(self):
        """全量测试文件生成个数、相同名称个数、标准生成个数是否都相同"""
        for index, comparison_file in enumerate(self.comparison_paths):
            with open(comparison_file, newline='') as csvfile:
                reader = csv.reader(csvfile)
                next(reader)
                comparison_nums = next(reader)[:3]
                self.assertEqual(comparison_nums[0], comparison_nums[2],
                                 f'{self.standard_names[index]}的文件生成个数与标准生成个数不同')
                self.assertEqual(comparison_nums[1], comparison_nums[2],
                                 f'{self.standard_names[index]}的相同名称个数与标准生成个数不同')

    def test_csv_value_difference(self):
        """全量测试，验证比较值是否在允许的范围内"""
        for index, comparison_file in enumerate(self.comparison_paths):
            model_parameters = self.standard_names[index].split('-')
            model_name = model_parameters[0]
            with open(comparison_file, newline='') as csvfile:
                reader = csv.reader(csvfile)
                self.validate_comparison_values(model_name, reader)
