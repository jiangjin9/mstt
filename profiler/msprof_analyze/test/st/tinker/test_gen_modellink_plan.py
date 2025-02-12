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

import multiprocessing
import os
import re
import shutil
import sys
import unittest
import uuid
from collections import namedtuple
from unittest import mock

sys.path.append("/")

from profiler.msprof_analyze.tinker.utils.utils import project_root, read_file
from profiler.msprof_analyze.tinker.search import gen_modellink_plan

Strategy = namedtuple('Strategy', ['tp', 'pp', 'dp', 'sp', 'zero', 'mbs', 'num_layer_list', 'rc'])
Performance = namedtuple('Performance', ['time_cost', 'mem_cost', 'time_costs', 'mem_costs', 'token_per_npu_sec'])
ST_DATA_PATH = os.getenv("MSTT_PROFILER_ST_DATA_PATH",
                         "/home/dcs-50/smoke_project_for_msprof_analyze/mstt_profiler/st_data/tinker_data")


class TestGenModellinkPlan(unittest.TestCase):
    def __init__(self,*args,**kwargs):
        super(TestGenModellinkPlan,self).__init__(*args,**kwargs)

    @classmethod
    def tearDownClass(cls):
        """
        关闭作用域
        :return:
        """
        mock.patch.stopall()

    @staticmethod
    def _convert_to_obj(data_dict):
        """
        拆分字典为对象
        :param data_dict:
        :return:
        """
        strategy_attr_list = getattr(Strategy, '_fields')
        strategy_dict = {}
        for strategy_attr in strategy_attr_list:
            strategy_dict[strategy_attr] = data_dict.get(strategy_attr, None)
        strategy = Strategy(**strategy_dict)
        performance_attr_list = getattr(Performance, '_fields')
        performance_dict = {}
        for performance_attr in performance_attr_list:
            performance_dict[performance_attr] = data_dict.get(performance_attr, None)
        performance = Performance(**performance_dict)
        return performance, strategy

    @staticmethod
    def _convert_to_dict(line):
        """
        解析行内容，形成字典
        :param line:
        :return:
        """
        striped_line = line.strip()
        pattern = r'([^,\s]+)\s*=\s*([^A-Za-z]+)'
        matches = re.findall(pattern, striped_line)
        # 将提取结果转换为字典
        data_dict = {key.strip(): value.rstrip(', ') for key, value in matches}
        # token/npu/sec 不能作为属性的命名，故需做一道转换
        convert_pair = ('token/npu/sec', 'token_per_npu_sec')
        org_value = data_dict.get(convert_pair[0], None)
        del data_dict[convert_pair[0]]
        data_dict[convert_pair[1]] = org_value
        return data_dict

    def test_search_result(self):
        """
        端到端测试search结果
        :return:
        """
        # 模拟命令行入参
        cpu_count = multiprocessing.cpu_count()
        cpus = 10 if cpu_count is None else cpu_count
        unique_id = uuid.uuid1()
        save_path = f'./temp_{unique_id}'
        sys.argv = ['gen_modellink_plan.py', '--model-name', 'llama2', '--model-size', '7b', '--global-batch-size',
                    '32', '--num-nodes', '1', '--num-npus-per-node', '8',
                    '--memory-limit', '56000', '--profiled-data-path',
                    '../standard_profiled_data/llama2-7b',
                    '--cpus', f'{cpus}', '--profiled-data-path',
                    os.path.join(ST_DATA_PATH, 'standard_profiled_data', 'llama2-7b'), '--output-dir', save_path]

        patch = mock.patch('tinker.search.gen_modellink_plan.print_args').start()
        gen_modellink_plan.main()
        log_file_path = patch.call_args[0][0].log_file
        log_output = read_file(log_file_path)

        if os.path.exists(save_path):
            # 删除文件夹及其所有内容
            shutil.rmtree(save_path)

        # 获取实测
        self.assertIsNotNone(log_output)
        filtered_experimental_data = self._filter_records(log_output.splitlines())

        # 获取标准输出文件

        standard_output_file = os.path.join(ST_DATA_PATH, 'standard_search_data/llama2-7b-result.txt')
        with open(standard_output_file, 'r', encoding='utf-8') as file:
            standard_output = file.readlines()
        self.assertIsNotNone(standard_output)
        filtered_standard_output = self._filter_records(standard_output)

        # 转为字典
        standard_output_dict, standard_best = self._process_metrics(filtered_standard_output)
        experimental_data_dict, experimental_best = self._process_metrics(filtered_experimental_data)

        self.assertEqual(len(standard_output_dict), len(experimental_data_dict), '结果数量应一致')
        self.assertEqual(standard_best, experimental_best, '标准最佳结果 != 测试的最佳结果')

        for key, value in experimental_data_dict.items():
            self.assertEqual(standard_output_dict.get(key, None), value, msg='标准结果 != gen_modellink_plan 实际结果。')

    def _filter_records(self, printed_output: list):
        """
        打印结果过滤掉无关信息
        :param printed_output:
        :return:
        """
        start_idx = None
        for i, line in enumerate(printed_output):
            if line.startswith('token/npu/sec ='):
                start_idx = i
                break
        self.assertIsNotNone(start_idx)

        end_idx = None
        for j in range(start_idx, len(printed_output)):
            if printed_output[j].startswith('[TOTAL TIME]'):
                end_idx = j
                break

        self.assertIsNotNone(end_idx)

        res = printed_output[start_idx: end_idx]
        return res

    def _process_metrics(self, content: list):
        """
        提取 search结果，转为 Strategy -> Performance 形式的dict
        :param content:
        :return:
        """
        all_results = {}
        best_result = None
        best_idx = None
        for i, line in enumerate(content):
            # 打印结果，以 Best结束
            if 'Best' in line:
                best_idx = i
                next_line = content[i + 1]
                best_data = TestGenModellinkPlan._convert_to_dict(next_line)
                performance, strategy = TestGenModellinkPlan._convert_to_obj(best_data)
                best_result = (performance, strategy)
                break
            # 使用正则表达式提取键值对
            data_dict = TestGenModellinkPlan._convert_to_dict(line)

            # clean code 要求
            performance, strategy = TestGenModellinkPlan._convert_to_obj(data_dict)

            all_results[strategy] = performance
        self.assertIsNotNone(best_idx)
        # best_idx 的含义是所有未去重的并行策略；all_results则是去重后的并行策略
        self.assertEqual(best_idx, len(all_results), '结果中存在重复的并行策略！')
        return all_results, best_result
