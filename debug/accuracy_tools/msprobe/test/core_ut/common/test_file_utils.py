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
from msprobe.core.common.file_utils import FileChecker
from msprobe.core.common.file_utils import check_file_size
from msprobe.core.common.file_utils import check_path_before_create
from msprobe.core.common.exceptions import FileCheckException

class TestFileUtils(TestCase):

    def test_check_path_type(self):
        with self.assertRaises(FileCheckException) as context:
            FileChecker._check_path_type("err_file")
        self.assertEqual(context.exception.code, FileCheckException.ILLEGAL_PARAM_ERROR)

    def test_check_file_size(self):
        with self.assertRaises(FileCheckException) as context:
            check_file_size("xxx.txt", 100)
        self.assertEqual(context.exception.code, FileCheckException.INVALID_FILE_ERROR)

    def test_check_path_before_create_long_path(self):
        with self.assertRaises(FileCheckException) as context:
            long_file_path = "xxx"*4094+".txt"
            check_path_before_create(long_file_path)
        self.assertEqual(context.exception.code, FileCheckException.ILLEGAL_PATH_ERROR)

    def test_check_path_before_create_invalid_char(self):
        with self.assertRaises(FileCheckException) as context:
            invalid_file_path = "***.txt"
            check_path_before_create(invalid_file_path)
        self.assertEqual(context.exception.code, FileCheckException.ILLEGAL_PATH_ERROR)

