from abc import ABC, abstractmethod


class BlockAdapter(ABC):
    def __init__(self, name, module):
        self.name = name
        self.module = module
        self.output_name = self.get_output_name()

    @abstractmethod
    def origin_forward(self, *args, **kwargs):
        """原生前向逻辑，其中若截断了原有前向，则需要手动确定后续逻辑要用的张量，作为返回值返回"""
        pass

    @abstractmethod
    def get_output_name(self):
        """指定`origin_forward`返回张量的字符串名称，供匹配到下个子图的输入张量"""
        return None

    @abstractmethod
    def weight_module(self):
        """返回该block中会占用显存的module"""
        pass

    @abstractmethod
    def copy_method_module(self, other):
        """将`self.module`中被`origin_forward`使用的方法和module复制到other中"""
        pass
    