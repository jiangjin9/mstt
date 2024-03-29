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

from data.ptdbg_parser import PtdbgCell


class TestPtdbgCellCase(unittest.TestCase):
    def setUp(self):
        pass
    
    def test_equal(self):
        data1 = [1, 2, 3, 4, 5]
        data2 = [1, 2, 3, 4]
        data3 = [1, 2, 3, 4, 6]
        result1 = PtdbgCell._equal(data1, data2)
        self.assertFalse(result1)
        result2 = PtdbgCell._equal(data1, data3)
        self.assertFalse(result2)
        result3 = PtdbgCell._equal(data1, data1)
        self.assertTrue(result3)
    
    def test_name_map(self):
        name1 = PtdbgCell._name_map('add', 0)
        self.assertEqual(name1, 'add_0')
        name2 = PtdbgCell._name_map('add_test', 0)
        self.assertEqual(name2, 'add_test_0')
        name3 = PtdbgCell._name_map('conv_relu', 1)
        self.assertEqual(name3, 'conv_relu_1')
    
    def test_process_name(self):
        result1 = PtdbgCell._process_name('Functional_relu_0_forward_output')
        self.assertEqual(result1, ['Functional', 'relu', '0', 'forward', 'output'])
        result2 = PtdbgCell._process_name('Functional_relu_test_123_0_forward_output')
        self.assertEqual(result2, ['Functional', 'relu_test_123', '0', 'forward', 'output'])
        result3 = PtdbgCell._process_name('Functional___relu___0_forward_output')
        self.assertEqual(result3, ['Functional', 'relu', '0', 'forward', 'output'])
    
    def tearDown(self):
        pass
