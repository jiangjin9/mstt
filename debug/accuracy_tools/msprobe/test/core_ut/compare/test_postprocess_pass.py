#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2024-2024. Huawei Technologies Co., Ltd. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License");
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
"""
from unittest import TestCase
from msprobe.core.compare.layer_mapping.postprocess_pass import extract_next_item_last_number

class TestFileUtils(TestCase):

    def test_check_path_type_None(self):
        input_data = "conv1.Conv2d.forward.input"
        prefix = "Conv2d"
        none_result = extract_next_item_last_number(input_data, prefix)
        self.assertEqual(none_result, None)

    def test_check_path_type_find_result(self):
        input_data = "conv1.Conv2d.forward.input.conv1"
        prefix = "conv1"
        result_2 = extract_next_item_last_number(input_data, prefix)
        self.assertEqual(result_2, 2)




input_data = "conv1.Conv2d.forward.input.conv1"
prefix = "conv1"
result = extract_next_item_last_number(input_data, prefix)
print(result)