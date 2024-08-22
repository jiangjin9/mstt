import unittest
import pytest
from msprobe.pytorch.visualization.graph.multi_data import MultiData
from msprobe.pytorch.visualization.utils import GraphConst

class TestMultiData(unittest.TestCase):

    def setUp(self):
        self.multi_data = MultiData()
        self.key_list =  [GraphConst.MULTI_DATA_KEY, GraphConst.MULTI_OUTPUT_KEY,
                          GraphConst.MULTI_INPUT_KEY, GraphConst.MULTI_SUGGEST_KEY]

    def test_init(self):
        self.assertEqual(self.multi_data._repeat_time, 1)
        for key in self.key_list:
            self.assertEqual(self.multi_data._data[0][key], {})

    def test_independence_in_repeats(self):
        test_key = self.key_list[1]
        self.multi_data.set_repeat_time(3)
        # index0下写入数据
        self.multi_data.set_data(test_key, {'index0':1})
        self.assertEqual(self.multi_data.get_data(test_key), {'index0':1})
        # 切换到index2下检查数据，写入数据
        self.multi_data.set_index(2)
        self.assertEqual(self.multi_data.get_data(test_key), {})
        self.multi_data.set_data(test_key, {'index2':1})
        self.assertEqual(self.multi_data.get_data(test_key),  {'index2':1})
        # 切换会index0，检查数据独立性
        self.multi_data.set_index(0)
        self.assertEqual(self.multi_data.get_data(test_key), {'index0':1})

    def test_bad_case(self):
        self.assertNotEqual(self.multi_data._repeat_time, 5)
        # 正确的重复次数设置
        self.multi_data.set_repeat_time(5)
        self.assertEqual(self.multi_data._repeat_time, 5)
        # 不正确的重复次数设置
        self.multi_data.set_repeat_time(0)
        self.assertEqual(self.multi_data._repeat_time, 5)
        # 正确的index设置
        self.assertNotEqual(self.multi_data._index, 2)
        self.multi_data.set_index(2)
        self.assertEqual(self.multi_data._index, 2)
        # 不正确的index设置
        with pytest.raises(Exception):
            self.multi_data.set_index(5)
        self.assertEqual(self.multi_data._index, 2)
    
    def test_data_output(self):
        test_key = self.key_list[1]
        self.multi_data.set_repeat_time(3)
        # 数据写入
        self.multi_data.set_data(test_key, {'index0':1})
        self.multi_data.set_index(1)
        self.multi_data.set_data(test_key, {'index1':1})
        self.multi_data.set_index(2)
        self.multi_data.set_data(test_key, {'index2':1})
        # 批量数据输出
        result = self.multi_data.to_dict(test_key)
        self.assertEqual(result, [{'index0':1}, {'index1':1}, {'index2':1}])
