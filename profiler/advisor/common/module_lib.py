import logging

from profiler.advisor.analyzer.scheduling.fusion_ops.fusion_ops_analyzer import TimelineFusionOpsAnalyzer
from profiler.advisor.analyzer.overall.overall_analyzer import OverallSummaryAnalyzer

from profiler.advisor.dataset.timeline_event_dataset import TimelineEventDataset

logger = logging.getLogger()


class AnalysisScope:
    supported_dims = ["computing", "scheduling", "communication", "overall", "dataloader"]

    @staticmethod
    def get_analyzer(dimension, analyzer_name, is_inference=False):
        if is_inference:
            return getattr(InferenceAnalysisScope, dimension)().get(analyzer_name)
        return getattr(TrainAnalysisScope, dimension)().get(analyzer_name)

    @staticmethod
    def analyzer_list(dim=None, is_inference=False):
        analyzer_list = []
        dims = [dim] if dim else AnalysisScope.supported_dims
        for dim in dims:
            analyzer_list += list(getattr(InferenceAnalysisScope, dim)().keys()) if is_inference else list(
                getattr(TrainAnalysisScope, dim)().keys())
        return analyzer_list


class TrainAnalysisScope(AnalysisScope):

    @staticmethod
    def computing():
        return dict()

    @staticmethod
    def scheduling():
        return dict(
            timeline_fusion_ops=TimelineFusionOpsAnalyzer
        )

    @staticmethod
    def communication():
        return dict()

    @staticmethod
    def overall():
        return dict(
            overall_summary=OverallSummaryAnalyzer
        )

    @staticmethod
    def dataloader():
        return dict()


class InferenceAnalysisScope(AnalysisScope):
    @staticmethod
    def computing():
        return dict()

    @staticmethod
    def scheduling():
        return dict()

    @staticmethod
    def communication():
        return dict()

    @staticmethod
    def overall():
        return dict()

    @staticmethod
    def dataloader():
        return dict()


class AnalyzerToDataset:
    analyzer_to_dataset = {
        "overall_summary": [],
        "timeline_fusion_ops": [TimelineEventDataset]
    }

    @staticmethod
    def get_dataset(analyzer_name):
        return AnalyzerToDataset.analyzer_to_dataset.get(analyzer_name)
