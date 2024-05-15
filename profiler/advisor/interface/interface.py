import os

from profiler.advisor.analyzer.schedule.fusion_ops.fusion_ops_analyzer import TimelineFusionOpsAnalyzer
from profiler.advisor.utils.utils import Timer
from profiler.advisor.analyzer.cluster.slow_rank_analyser import SlowRankAnalyzer
from profiler.advisor.analyzer.cluster.slow_link_analyser import SlowLinkAnalyzer
from profiler.advisor.analyzer.overall.overall_summary_analyzer import OverallSummaryAnalyzer
from profiler.advisor.analyzer.computation.npu_fused.npu_slow_advice import NpuSlowAnalyzer

class Interface:
    supported_analyzer = {
        "schedule": [TimelineFusionOpsAnalyzer],
        "computation": [],
        "communication": [],
        "overall": [OverallSummaryAnalyzer],
        "dataloader": [],
        "cluster": [SlowRankAnalyzer, SlowLinkAnalyzer]
    }

    all_dimension = supported_analyzer.keys()

    def __init__(self, **kwargs):
        self.collection_path = os.path.realpath(kwargs.get("profiling_path"))

    @staticmethod
    def get_analyzer(dimension):
        return Interface.supported_analyzer.get(dimension, [])

    def get_result(self: any, dimension: str, render_html=False, **kwargs):
        """
        :Param mode: affinity apis, ai cpu and so on.
        """
        result_list = []
        analyzer_list = self.get_analyzer(dimension)
        for idx, clss in enumerate(analyzer_list):
            if clss and callable(clss):
                analyzer = clss(collection_path = self.collection_path, **kwargs)
                result_list.append(analyzer.optimize(**kwargs))
                if render_html and idx == len(analyzer_list) - 1:
                    if hasattr(analyzer, "html_render"):
                        analyzer.html_render.render_html()
                    analyzer.html_render.save_to_file(f'att_advisor_{Timer().strftime}.html')
        return result_list


if __name__ == "__main__":
    Interface()
