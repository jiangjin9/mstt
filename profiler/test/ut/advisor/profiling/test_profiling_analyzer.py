import os
import unittest

from build.lib.profiler.advisor.analyzer.computation.profiling_analyzer import ProfilingAnalyzer
from profiler.advisor.common.constant import CANN_VERSION_C15
from profiler.advisor.utils.utils import get_supported_subclass
from test.tools.tool import recover_env


class TestProfilingAnalyzer(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        recover_env()

    # def test_profiling_optimize_and_make_render(self):
    #     data_root_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))),
    #                                  "data/profiling_result", "cann700cnnTest_0001_20240113084145.001_ascend_pt")
    #     kwargs = {
    #         "analysis_mode": "profiling",
    #         "data_dir": data_root_dir
    #     }

    #     data_list = Collector().load(white_list=['timeline_event_dataset', 'profiling_dataset'], **kwargs)
    #     # 获取所有ProfilingAnalyzerBase支持cann版本的子类
    #     classes = get_supported_subclass(ProfilingAnalyzer, CANN_VERSION_C15)

    #     results_list = []
    #     for analyzer_clazz in classes:
    #         analyzer = analyzer_clazz(CANN_VERSION_C15)
    #         results_list.append(analyzer.optimize(data=data_list))

    #     # there has results_list and one problem dynamic shape here
    #     self.assertTrue(len(results_list) == 1)

    #     if hasattr(analyzer, 'html_render'):
    #         analyzer.html_render.render_html()
    #         analyzer.html_render.save_to_file(f'ma_advisor_test.html')

    #     self.assertTrue(hasattr(analyzer, 'html_render'))
    
    

