import os
from abc import ABC, abstractmethod
from ..common.exceptions import StepException
from ..visualization.json_parse_graph import compare_graph


def run_parallel_ut(config):
    pass


def compare_distrbuted(config):
    pass


def build_step_post_process(config):
    if not config.on_step_end:
        return None
    if config.on_step_end == StepPostProcess.SingleAPICheck:
        return SingleAPICheck(config)
    elif config.on_step_end == StepPostProcess.Compare:
        return AutoCompare(config)
    elif config.on_step_end == StepPostProcess.GraphCompare:
        return GraphCompare(config)
    else:
        raise StepException(StepException.InvalidPostProcess, f"step后处理须配置为"
            f"'{StepPostProcess.SingleAPICheck}'或'{StepPostProcess.Compare}'，"
            f"实际配置为{config.on_step_end}")


class StepPostProcess(ABC):
    SingleAPICheck = 'single_api_check'
    Compare = 'compare'
    GraphCompare = 'compare_graph'


class SingleAPICheck:
    def __init__(self, config):
        self.config = config

    def run(self):
        run_parallel_ut(self.config)

class AutoCompare:
    def __init__(self, config):
        self.config = config

    def run(self):
        compare_distrbuted(self.config.bench_dump_path, self.config.dump_path)


class GraphCompare:
    def __init__(self, config):
        self.config = config

    def run(self):
        self.compare_graph()

    def compare_graph(self):
        if self.config.step and self.config.current_iter not in self.config.step:
            return
        if self.config.step is None:
            step = 'step0'
        else:
            step = 'step' + str(self.config.current_iter)
        n_path = os.path.join(self.config.dump_path, step)
        b_path = os.path.join(self.config.bench_dump_path, step)
        if self.config.rank:
            rank = 'rank' + str(self.config.rank)
        else:
            rank = 'rank0'
        n_path_rank = os.path.join(n_path, rank)
        if not os.path.exists(n_path_rank):
            rank = 'rank'
            n_path_rank = os.path.join(n_path, rank)
        b_path_rank = os.path.join(b_path, rank)
        if not os.path.exists(b_path_rank):
            raise StepException(StepException.InvalidPostProcess, f'路径{b_path_rank}不存在，比对失败')
        compare_graph(n_path_rank, b_path_rank, self.config.on_step_end_path)
