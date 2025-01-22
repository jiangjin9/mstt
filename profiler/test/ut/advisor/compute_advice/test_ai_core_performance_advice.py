import csv
import os
import shutil
import stat

import unittest
from profiler.advisor.interface.interface import Interface
from profiler.advisor.common.analyzer_scopes import SupportedScopes
from profiler.advisor.dataset.timeline_event_dataset import ComputationAnalysisDataset


class TestAICorePerformanceAdvice(unittest.TestCase):
    TMP_DIR = "./ascend_pt"
    OUTPUT_DIR = "./ascend_pt/ASCEND_PROFILER_OUTPUT"
    interface = None
    err_interface = None

    def tearDown(self):
        if os.path.exists(TestAICorePerformanceAdvice.TMP_DIR):
            shutil.rmtree(TestAICorePerformanceAdvice.TMP_DIR)
        self.clear_htmls()

    def setUp(self):
        if os.path.exists(TestAICorePerformanceAdvice.TMP_DIR):
            shutil.rmtree(TestAICorePerformanceAdvice.TMP_DIR)
        if not os.path.exists(TestAICorePerformanceAdvice.TMP_DIR):
            os.makedirs(TestAICorePerformanceAdvice.TMP_DIR)
        if not os.path.exists(TestAICorePerformanceAdvice.OUTPUT_DIR):
            os.makedirs(TestAICorePerformanceAdvice.OUTPUT_DIR)
        self.clear_htmls()

    @classmethod
    def clear_htmls(cls):
        current_path = os.path.dirname(os.path.abspath(__file__))
        for filename in os.listdir(current_path):
            # 检查文件是否以“att”开头
            if filename.startswith("att"):
                # 构建文件的完整路径
                file_path = os.path.join(current_path, filename)
                # 删除文件
                os.remove(file_path)


    @classmethod
    def create_kernel_details(cls):
        # create csv files
        csv_header = ['Step Id', 'Model ID', 'Task ID', 'Stream ID', 'Name', 'Type', 'Accelerator Core',
                      'Start Time(us)',
                      'Duration(us)', 'Wait Time(us)', 'Block Dim', 'Mix Block Dim', 'Input Shapes', 'Input Data Types',
                      'Input Formats', 'Output Shapes', 'Output Data Types', 'Output Formats', 'Context ID',
                      'aicore_time(us)',
                      'aic_total_cycles', 'aic_mac_ratio', 'aic_mac_int8_ratio', 'aic_cube_fops',
                      'aic_vector_fops',
                      'aiv_time(us)', 'aiv_total_cycles', 'aiv_vec_fp32_ratio', 'aiv_vec_fp16_ratio',
                      'aiv_vec_int32_ratio',
                      'aiv_vec_misc_ratio', 'aiv_cube_fops', 'aiv_vector_fops']
        csv_row1 = [1, 4294967295, 1265, 16, 'MatMul56', 'MatMul', 'AI_CORE', "172317\t", 21.2, 261.56, 9,
                    0,
                    '4,1025', 'INT64', 'FORMAT_ND', '4,1025', 'INT32', 'FORMAT_ND', 'N/A',
                    0, 0, 0, 0, 0, 0,
                    1.77, 29508, 0, 0, 0.0062, 0, 0, 5856]
        csv_row2 = [1, 4294967295, 1265, 16, 'Add2', 'Add', 'AI_VECTOR_CORE', "183317\t", 1.5, 261.56, 9,
                    0,
                    '4,1025', 'INT64', 'FORMAT_ND', '4,1025', 'INT32', 'FORMAT_ND', 'N/A',
                    0, 0, 0, 0, 0, 0,
                    1.77, 29508, 0, 0, 0.0062, 0, 0, 5856]
        csv_row3 = [1, 4294967295, 1265, 16, 'MatMul57', 'MatMul', 'AI_CORE', "189233\t", 3.14, 261.56, 9, 0,
                    '4,1025', 'INT64', 'FORMAT_ND', '4,1025', 'INT32', 'FORMAT_ND', 'N/A',
                    0, 0, 0, 0, 0, 0,
                    1.77, 29508, 0, 0, 0.0062, 0, 0, 5856]
        csv_row4 = [1, 4294967295, 1265, 16, 'Add1', 'Add', 'AI_CORE', "189933\t", 3.14, 261.56, 9, 0,
                    '4,1025', 'INT64', 'FORMAT_ND', '4,1025', 'INT32', 'FORMAT_ND', 'N/A',
                    2.3, 28888, 0.2, 0.1, 0.1, 0.7,
                    0, 0, 0, 0, 0, 0, 0, 0]

        with os.fdopen(os.open(f"{TestAICorePerformanceAdvice.OUTPUT_DIR}/kernel_details.csv",
                               os.O_WRONLY | os.O_CREAT, stat.S_IWUSR | stat.S_IRUSR), 'w', newline='') as fp:
            csv_writer = csv.writer(fp)
            csv_writer.writerow(csv_header)
            csv_writer.writerow(csv_row1)
            csv_writer.writerow(csv_row2)
            csv_writer.writerow(csv_row3)
            csv_writer.writerow(csv_row4)

    def test_ai_core_performance_data(self):
        self.create_kernel_details()
        interface = Interface(profiling_path=self.TMP_DIR)
        dimension = Interface.COMMUNICATION
        scope = SupportedScopes.AICORE_PERFORMANCE_ANALYSIS
        result = interface.get_result(dimension, scope, render_html=1, output_dict=False, profiling_path=self.TMP_DIR)
        self.assertEqual(2, len(result.data.get("带宽分析", [])))
        self.assertEqual(1, len(result.data.get("带宽分析", []).get('data')))
        result.clear()