class PreheatCounter:
    def __init__(self):
        # 当前预热step，某个api已经被调用的次数
        self.func_called_time: dict = dict()
        # 当前预热step，某个api已经被采样的次数
        self.func_sampled_time: dict = dict()
    def reset(self):
        self.__init__()

    def add_api_called_time(self, func_id: str):
        if func_id not in self.func_called_time:
            self.func_called_time[func_id] = 0
        self.func_called_time[func_id] += 1

    def get_api_called_time(self, func_id: str) -> int:
        return self.func_called_time.get(func_id, 0)

    def add_func_sampled_time(self, func_id: str):
        if func_id not in self.func_sampled_time:
            self.func_sampled_time[func_id] = 0
        self.func_sampled_time[func_id] += 1

    def get_func_sampled_time(self, func_id: str) -> int:
        return self.func_sampled_time.get(func_id, 0)

# 预热阶段每一步需要的计数器
# 注意：需要在每次迭代时重置
preheat_counter = PreheatCounter()