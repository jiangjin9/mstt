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
import unittest
from unittest import mock

from cluster_analysis import Interface
from common_func.constant import Constant


class TestInterface(unittest.TestCase):

    def test_empty_allocate_prof_data(self):

        with mock.patch("os.walk", return_value=[(None, [], None)]), \
             mock.patch("common_func.path_manager.PathManager.get_realpath", return_value=''):
            check = Interface({})
            ret = {}
            self.assertEqual(ret, check.allocate_prof_data())

    def test_pytorch_allocate_prof_data(self):
        dirs = ['xx_ascend_pt']
        with mock.patch("os.walk", return_value=[('a', dirs, None)]), \
             mock.patch("common_func.path_manager.PathManager.get_realpath", return_value=''), \
             mock.patch("cluster_data_preprocess.pytorch_data_preprocessor.PytorchDataPreprocessor.get_data_map",
                        return_value={1: 1}):
            check = Interface({})
            self.assertEqual(1, len(check.allocate_prof_data()))

    def test_mindspore_allocate_prof_data(self):
        dirs = ['xx_ascend_ms']
        with mock.patch("os.walk", return_value=[('a', dirs, None)]), \
             mock.patch("common_func.path_manager.PathManager.get_realpath", return_value=''), \
             mock.patch("cluster_data_preprocess.mindspore_data_preprocessor.MindsporeDataPreprocessor.get_data_map",
                        return_value={1: 1}):
            check = Interface({})
            self.assertEqual(1, len(check.allocate_prof_data()))

    def test_both_allocate_prof_data(self):
        dirs = ['xx_ascend_ms', 'xx_ascend_pt']
        with mock.patch("os.walk", return_value=[('a', dirs, None)]), \
             mock.patch("common_func.path_manager.PathManager.get_realpath", return_value=''), \
             mock.patch("cluster_data_preprocess.mindspore_data_preprocessor.MindsporeDataPreprocessor.get_data_map",
                        return_value={1: 1}), \
                mock.patch("cluster_data_preprocess.mindspore_data_preprocessor.MindsporeDataPreprocessor.get_data_map",
                           return_value={1: 1}):
            check = Interface({})
            self.assertEqual(0, len(check.allocate_prof_data()))
