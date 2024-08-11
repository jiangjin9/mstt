# coding=utf-8
import unittest
from msprobe.mindspore.compare.ms_compare import MSComparator

npu_dict = {'op_name': ['ops_conv2d_0_forward_input.0', 'ops_conv2d_0_forward_input.1',
                        'ops_conv2d_0_forward_input.2', 'ops_conv2d_0_forward_output'],
            'input_struct': [('Float32', [1, 1, 28, 28]), ('Float32', [16, 1, 5, 5]),
                             ('Float32', [16])],
            'output_struct': [('Float32', [1, 16, 28, 28])],
            'summary': [[3.029174327850342, -2.926689624786377, -0.06619918346405029],
                        [0.19919930398464203, -0.19974489510059357, 0.006269412115216255],
                        [0.19734230637550354, -0.18177609145641327, 0.007903944700956345],
                        [2.1166646480560303, -2.190781354904175, -0.003579073818400502]], 'stack_info': []}

bench_dict = {'op_name': ['ops_conv2d_0_forward_input.0', 'ops_conv2d_0_forward_input.1',
                          'ops_conv2d_0_forward_input.2', 'ops_conv2d_0_forward_output'],
              'input_struct': [('Float32', [1, 1, 28, 28]), ('Float32', [16, 1, 5, 5]),
                               ('Float32', [16])],
              'output_struct': [('Float32', [1, 16, 28, 28])],
              'summary': [[3.029174327850342, -2.926689624786377, -0.06619918346405029],
                          [0.19919930398464203, -0.19974489510059357, 0.006269412115216255],
                          [0.19734230637550354, -0.18177609145641327, 0.007903944700956345],
                          [2.1166646480560303, -2.190781354904175, -0.003579073818400502]], 'stack_info': []}

class TestUtilsMethods(unittest.TestCase):


    def test_check_op_ms(self):
        fuzzy_match = False
        msComparator=MSComparator()
        result = msComparator.check_op(npu_dict, bench_dict, fuzzy_match)
        self.assertEqual(result, True)
