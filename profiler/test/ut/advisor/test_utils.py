import os
import unittest

from profiler.advisor.analyzer.computation.aicpu.aicpu_checker import AicpuChecker
from profiler.advisor.analyzer.computation.op_compile.dynamic_shape_checker import DynamicShapeChecker
from profiler.advisor.analyzer.computation.bound.block_dim_checker import BlockDimChecker
from profiler.advisor.analyzer.computation.bound.operator_bound_checker import OperatorBoundChecker
from profiler.advisor.analyzer.computation.operator_checker import OperatorChecker
import profiler.advisor.common.constant as constant
from profiler.advisor.utils.utils import get_supported_subclass, singleton


@singleton
class SingletonTest:
    @property
    def timeline_dir(self)    :
        return self._timeline_dir
    
    @property
    def id(self):
        return self._id
    
    def __init__(self, collection_path=None, **kwargs) -> None:
        self._timeline_dir = collection_path
        self._id = kwargs.get('id')


class TestProfilingAnalyzer(unittest.TestCase):
    @classmethod
    def test_get_supported_subclass(cls):
        clazz = get_supported_subclass(OperatorChecker, constant.DEFAULT_CANN_VERSION)
        assert clazz.__contains__(OperatorBoundChecker)
        assert clazz.__contains__(AicpuChecker)
        assert clazz.__contains__(DynamicShapeChecker)
        assert clazz.__contains__(BlockDimChecker)
       
    @classmethod 
    def test_singleton(cls):
        single1 = SingletonTest(collection_path="data_path_1", id='single1')
        single2 = SingletonTest(collection_path="data_path_2", id='single2')
        single3 = SingletonTest(collection_path="data_path_1", id='single3')
        assert single1.id != single2.id
        assert single1.id == single3.id

    
    
if __name__ == '__main__':
    TestProfilingAnalyzer.test_get_supported_subclass()
    TestProfilingAnalyzer.test_singleton()