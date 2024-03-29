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

from tool.id_manager import IdManager


class TestIdManagerCase(unittest.TestCase):
    def setUp(self):
        IdManager.clear()

    def test_get_id(self):
        id1 = IdManager.get_id('add')
        self.assertEqual(id1, 'add_0')
        id2 = IdManager.get_id('mul')
        self.assertEqual(id2, 'mul_0')
        id3 = IdManager.get_id('add')
        self.assertEqual(id3, 'add_1')
    
    def test_get_next_id(self):
        id1 = IdManager.get_next_id('add')
        self.assertEqual(id1, 'add_0')
        id2 = IdManager.get_id('add')
        self.assertEqual(id1, id2)
        id3 = IdManager.get_id('add')
        self.assertNotEqual(id2, id3)
        id4 = IdManager.get_next_id('add')
        id5 = IdManager.get_next_id('add')
        self.assertEqual(id4, id5)
    
    def test_find_pair_id(self):
        id1 = IdManager.get_id('add')
        id2 = IdManager.get_id('add')
        id3 = IdManager.get_id('add', is_forward=False)
        pair_id1 = IdManager.find_pair_id(id2)
        pair_id2 = IdManager.find_pair_id(id3)
        self.assertEqual(pair_id1, id3)
        self.assertEqual(pair_id2, id2)
        pair_id3 = IdManager.find_pair_id('add_5')
        self.assertEqual(pair_id3, '')
        pair_id4 = IdManager.find_pair_id('12345')
        self.assertEqual(pair_id4, '')
    
    def tearDown(self):
        pass
