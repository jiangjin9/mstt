import os

from profiler.advisor.analyzer.scheduling.fusion_ops.fusion_ops_analyzer import TimelineFusionOpsAnalyzer
from profiler.advisor.analyzer.overall.overall_analyzer import OverallSummaryAnalyzer
from profiler.advisor.dataset.timeline_event_dataset import TimelineEventDataset
from profiler.advisor.utils.utils import Timer
from profiler.advisor.result.result import OptimizeResult
from profiler.advisor.analyzer.cluster.slow_rank_analyser import SlowRankAnalyzer
from profiler.advisor.analyzer.cluster.slow_link_analyser import SlowLinkAnalyzer


class Interface:
    supported_analysiser = {
        "computing": [],
        "scheduling": [TimelineFusionOpsAnalyzer],
        "communication": [],
        "overall": [],
        "dataloader": [],
        "cluster": [SlowRankAnalyzer, SlowLinkAnalyzer]
    }

    all_dimension = supported_analysiser.keys()

    def __init__(self, **kwargs):
        self.collection_path = os.path.realpath(kwargs.get("profiling_path"))

    @staticmethod
    def get_analyzer(dimension, is_inference=False):
        return Interface.supported_analysiser.get(dimension, [])

    def get_result(self: any, dimension: str, render_html=False, **kwargs):
        """
        :Param mode: affinity apis, ai cpu and so on.
        """
        result_list = []
        analysiser_list = self.get_analyzer(dimension, kwargs.get("is_inference", False))
        for idx, clss in enumerate(analysiser_list):
            if clss and callable(clss):
                analysiser = clss(collection_path = self.collection_path, **kwargs)
                result_list.append(analysiser.optimize())
                if render_html and idx == len(analysiser_list) - 1:
                    if hasattr(analysiser, "html_render"):
                        analysiser.html_render.render_html()
                    analysiser.html_render.save_to_file(f'att_advisor_{Timer().strftime}.html')
        return result_list


if __name__ == "__main__":
    Interface()
