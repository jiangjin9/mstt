from abc import abstractmethod, ABCMeta


class BaseAnalyzer(metaclass=ABCMeta):

    @abstractmethod
    def optimize(self):
        pass

    @abstractmethod
    def make_record(self):
        pass

    @abstractmethod
    def make_render(self):
        pass
