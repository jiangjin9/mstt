from abc import abstractmethod, ABCMeta
from profiler.advisor.display.html.render import HTMLRender

dataset_cls_list = []

class BaseAnalyzer(metaclass=ABCMeta):
    def __init__(self, collection_path, dataset_cls_list, n_processes: int = 1, cann_version=None, torch_version=None, **kwargs):
        self.n_processes = n_processes
        self.cann_version = cann_version
        self.torch_version = torch_version
        self.html_render = HTMLRender()
        self.collection_path = collection_path
        self.kwargs = kwargs
        self.event_dataset_list = self.get_dataset_dict(dataset_cls_list)

    @abstractmethod
    def optimize(self):
        pass

    @abstractmethod
    def make_record(self):
        pass

    @abstractmethod
    def make_render(self):
        pass

    def get_dataset_dict(self, dataset_cls_list):
        datasets = {key: [] for key in dataset_cls_list}

        for dataset_cls in dataset_cls_list:
            if dataset_cls and callable(dataset_cls):
                datasets[dataset_cls] = dataset_cls(self.collection_path, **self.kwargs)
        return datasets
