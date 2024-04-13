import os

from profiler.advisor.common.module_lib import AnalysisScope, AnalyzerToDataset
from profiler.advisor.utils.utils import Timer


class Interface:
    def __init__(self, **kwargs):
        self.collection_path = os.path.realpath(kwargs.get("profiling_path"))
        self._analyzer_controller = AnalyzerController(**kwargs)
        self._dataset_controller = DatasetController(collection_path=self.collection_path, **kwargs)

    def get_result(self: any, dimension: str, mode: str=None, render_html=False, **kwargs):
        """
        :Param mode: affinity apis, ai cpu and so on.
        """
        analyzer = self._analyzer_controller.create_analyzer(dimension, mode, kwargs.get("is_inference", False))

        datasets = self._dataset_controller.create_dataset(mode)
        if not analyzer:
            return

        if datasets:
            result = analyzer.optimize(*datasets)
        else:
            result = analyzer.optimize()

        if render_html:
            if hasattr(analyzer, "html_render"):
                analyzer.html_render.render_html()
            analyzer.html_render.save_to_file(f'att_advisor_{Timer().strftime}.html')

        return result


class AnalyzerController:

    def __init__(self, **kwargs):
        self.temp_input_path = None
        self.kwargs = kwargs

    def create_analyzer(self, dimension, mode: str, is_inference=False):
        clss = AnalysisScope.get_analyzer(dimension, mode, is_inference)
        if clss and callable(clss):
            return clss(**self.kwargs)
        return None


class DatasetController:

    def __init__(self, **kwargs):
        self.collection_path = kwargs.get("collection_path")
        self.kwargs = kwargs

    def create_dataset(self, mode):
        dataset_cls_list = AnalyzerToDataset.get_dataset(mode)

        datasets = []
        for dataset_cls in dataset_cls_list:
            if dataset_cls and callable(dataset_cls):
                datasets.append(dataset_cls(self.collection_path, **self.kwargs))

        return datasets


if __name__ == "__main__":
    Interface()
