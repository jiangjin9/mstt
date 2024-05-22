import os
import unittest

from profiler.advisor.config.config import Config
from profiler.advisor.common import constant
from test.tools.tool import recover_env


class TestProfilingDataset(unittest.TestCase):

    def setUp(self):
        self.data_root_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
                                          "data/profiling_result", "cann700cnnTest_0001_20240113084145.001_ascend_pt")
        kwargs = {
            "analysis_mode": "profiling",
            "data_dir": self.data_root_dir
        }
        self.data_list = Collector().load(white_list=['timeline_event_dataset', 'profiling_dataset'], **kwargs)

    @classmethod
    def tearDownClass(cls) -> None:
        recover_env()

    def test_profiling_dataset_build(self):
        # check profiling data dir whether exists.
        self.assertTrue(os.path.exists(self.data_root_dir))
        self.assertTrue(self.data_list.__contains__('profiling_dataset_base'))

        self.assertTrue(self.data_list['profiling_dataset_base'][0])
        # check ge_info.db in profiling data.
        self.assertTrue(hasattr(self.data_list['profiling_dataset_base'][0], 'ge_info'))
        self.assertTrue(len(self.data_list['profiling_dataset_base'][0].ge_info.op_state_info_list) > 0)
        # check op_summary in profiling data.
        self.assertTrue(hasattr(self.data_list['profiling_dataset_base'][0], 'op_summary'))
        self.assertTrue(len(self.data_list['profiling_dataset_base'][0].op_summary.op_list) > 0)
        # check task_time in profiling data.
        self.assertTrue(hasattr(self.data_list['profiling_dataset_base'][0], 'task_time'))
        self.assertTrue(len(self.data_list['profiling_dataset_base'][0].task_time._tasks) > 0)
        # check msprof in profiling data.
        self.assertTrue(hasattr(self.data_list['profiling_dataset_base'][0], 'msprof'))
        self.assertTrue(len(self.data_list['profiling_dataset_base'][0].msprof.tasks) > 0)

    def test_profiling_type(self):
        # check profiling type
        self.assertTrue(hasattr(self.data_list['profiling_dataset_base'][0], 'PROF_TYPE'))
        self.assertTrue(self.data_list['profiling_dataset_base'][0].PROF_TYPE in constant.SUPPORTED_PROFILING_TYPE)
