# Copyright (c) 2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import abc
import itertools
import logging
import os.path
import sys
import time
import argparse
from collections import OrderedDict
from datetime import datetime, timezone, timedelta
from multiprocessing import Pool
from typing import Dict, Iterator, List

sys.path.append("./")
from tinker.search.data import ParallelStrategy, Metrics, TaskParam, SearchIntervalResult, StageData
from tinker.utils.utils import read_file, load_infos, print_result
from tinker.utils.logger import LOGGER, init_log
from tinker.search.cost_model import TinkerCostModel
from tinker.search.arguments import print_args, preprocess_args
from tinker.utils.convert_to_trainsh import convert_to_train_script
from tinker.utils.profile_args import ProfileArgs

MAX_FLOAT = 1.0e9
PRECISION_REDUNDANCY = 1.0e-7


class Optimizer(abc.ABC):

    def __init__(self, cost_model: TinkerCostModel, user_args, ):
        self.cost_model = cost_model
        self.user_args = user_args

    @abc.abstractmethod
    def search_parallel_strategies(self) -> Dict[ParallelStrategy, Metrics]:
        pass

    @abc.abstractmethod
    def process(self, strategy_to_metrics: Dict[ParallelStrategy, Metrics]):
        pass

    def optimize(self):
        strategies_to_metrics = self.search_parallel_strategies()
        self.process(strategies_to_metrics)


class ModelLinkOptimizer(Optimizer):

    def __init__(self, cost_model: TinkerCostModel, user_args):
        super().__init__(cost_model, user_args)
        self.script = self.read_pretrain_file()

    @staticmethod
    def _convert_to_num_layers(interval_layer_list):
        num_layer_list = [interval[1] - interval[0] + 1 for interval in interval_layer_list]
        num_layer_list[0] -= 1
        num_layer_list[-1] -= 2
        num_layers = ','.join(map(str, num_layer_list))
        return num_layers

    def search_parallel_strategies(self):
        task_params = self._gen_task_params()
        search_interval_results = self._parallel_task(task_params)
        return self._convert_to_dict(task_params, search_interval_results)

    def read_pretrain_file(self):
        # 若用户输入了 pretrain 的脚本路径，但该文件不存在，则报错
        if self.user_args.pretrain_script_path is not None:
            # 读文件
            LOGGER.info('find pretrain script, will write top strategies into it')
            try:
                script = read_file(self.user_args.pretrain_script_path)
            except (FileNotFoundError, RuntimeError):
                LOGGER.error(f'an error occurred when read file \'{self.user_args.pretrain_script_path}\'')
                raise
        else:
            script = ''
            LOGGER.info('the pretrain script path is empty in user input, will write top strategies into a blank file')
        LOGGER.info('result will store in %s', self.user_args.config_save_path)
        return script

    def process(self, strategy_to_metrics: Dict[ParallelStrategy, Metrics]):
        # step1 相同 time_cost, 不同 mem_cost, 取最小的mem_cost；
        if not strategy_to_metrics:
            LOGGER.info("no feasible config, exit")
            return

        sorted_by_time = sorted(strategy_to_metrics.items(), key=lambda item: (item[1].time_cost, item[1].mem_cost))
        result = OrderedDict()
        # 相同 time_cost, 不同 mem_cost, 取最小的mem_cost
        time_cost_set = set()
        for strategy, metric in sorted_by_time:
            if metric.time_cost not in time_cost_set:
                result[strategy] = metric

        # step2 转换脚本,取top10
        for config_rank, config_key in enumerate(result.keys()):
            config_result_pair = config_key, result.get(config_key)
            print_result(self.user_args, config_result_pair)
            # 1 相同 time_cost，不同 mem_cost，取最小的mem_cost；2 只存 top 10的pretrain脚本
            if config_rank + 1 <= 10:
                convert_to_train_script(self.user_args, config_result_pair, config_rank + 1, self.script)
                pass

        # step3 打印最优结果
        best_strategy = next(iter(result.items()))

        LOGGER.info('Best: ')
        # 其他打印 print_result(sorted(config_result_pairs, key=lambda x: x[3] if x[3] is not None else 1e9)[0])
        print_result(self.user_args, best_strategy)

    def _convert_to_dict(self, task_params, search_interval_results):
        result = dict()
        for task_param, search_interval_result in zip(task_params, search_interval_results):
            if not search_interval_result:
                continue
            for single_result in search_interval_result:
                num_layers = self._convert_to_num_layers(single_result.interval_layer_list)
                strategy = ParallelStrategy(task_param.profiled_args.mbs, task_param.cost_model_args.get('dp'),
                                            self.user_args.global_batch_size, task_param.pp,
                                            task_param.profiled_args.tp, task_param.profiled_args.sp,
                                            task_param.profiled_args.ep, task_param.cost_model_args['zero'],
                                            task_param.cost_model_args['recompute'], task_param.profiled_args.is_moe,
                                            num_layers)
                metrics = Metrics(single_result.time_costs, single_result.mem_costs, max(single_result.time_costs),
                                  max(single_result.mem_costs))
                result[strategy] = metrics
        return result

    def _gen_task_params(self):
        # task 是什么定义？ task的目的是为了生成 num_intervals_list，共同组成最终的并行策略
        args = self.user_args
        cost_model = self.cost_model
        profiled_args_list = cost_model.get_profile_arg_list()  # type: List[ProfileArgs]
        # 3. 通过观测数据，搜索相关策略
        task_params = []
        # 这里的逻辑应该是除 num_layer_list 之外的所有参数
        for profiled_args in profiled_args_list:
            profiled_args: ProfileArgs
            # 计算当前profiled_args下的 pp zero dp 取值范围
            num_npus = args.num_npus
            # todo 该类约束统一处理
            if num_npus % profiled_args.tp:
                continue
            # stage变量的搜索空间生成
            pp_space = TinkerCostModel.get_pp_range(num_npus, args.num_layers, profiled_args)  # type: Iterator
            zero_space = [0] if isinstance(profiled_args.ep, int) and profiled_args.ep > 1 else [0, 1]
            recompute_space = [0, 1]  # todo 支持逐block重计算，当前使用统一full recompute

            # 生成任务队列
            for pp, zero, recompute in itertools.product(pp_space, zero_space, recompute_space):
                dp = num_npus // pp // profiled_args.tp
                local_batch_size = dp * profiled_args.mbs
                if args.global_batch_size % local_batch_size or dp == 1 and zero:
                    continue
                cost_model_args = dict(dp=dp, zero=zero, recompute=recompute)
                blocks = self.cost_model.init_blocks(profiled_args, self.user_args.num_layers)
                for block in blocks:
                    block.update_cost_model_args(cost_model_args)
                # 头尾处理不做recompute
                for block in [blocks[0], blocks[-2], blocks[-1]]:
                    block.recompute = False
                task_param = TaskParam(pp, cost_model_args, profiled_args, blocks)
                task_params.append(task_param)
        return task_params

    def _parallel_task(self, task_params: List[TaskParam]) -> List[ParallelStrategy]:
        # 寻找最优的几种划分方式
        if self.user_args.cpus <= 1:
            results = [self._memory_and_rounds_search(task_param) for task_param in task_params]
        else:
            with Pool(self.user_args.cpus) as pool:
                results = pool.map(self._memory_and_rounds_search, task_params)
        return results

    def _memory_and_rounds_search(self, task_param: TaskParam):
        search_round = 5
        # 用于存储一些 memory_limit 较小但 time_cost 稍大的组合
        best_results = []
        next_memory_limit = self.user_args.memory_limit
        # 计算保留内存
        reserved_mems = TinkerCostModel.calc_reserved_mem_costs(task_param.pp, task_param.blocks)
        # 动态计算memory_limits
        while search_round > 0:
            memory_limits = [next_memory_limit - reserved_mem for reserved_mem in reserved_mems]
            interval_layer_list = self._dynamic_programming(task_param, memory_limits)
            if not interval_layer_list:
                break

            time_costs, mem_costs = self.cost_model.calculate_cost(task_param, interval_layer_list)
            search_interval_result = SearchIntervalResult(interval_layer_list, time_costs, mem_costs)
            best_results.append(search_interval_result)
            search_round -= 1
            next_memory_limit = max(search_interval_result.mem_costs)
            # float 精度原因，输出的next_memory_limit可能会和输入相同，导致并行策略重复，此处减一微小值
            next_memory_limit -= PRECISION_REDUNDANCY

        return best_results

    def _dynamic_programming(self, param: TaskParam, memory_limits: List[float]):
        """
        指定 memory_limit 下的最优结果
        @param param: 入参
        @param memory_limits: 各stages的reserved内存开销，刻画内存碎片
        @return: 最优结果
        """
        num_all_blocks = len(param.blocks)
        profile_args = param.blocks[0].profile_args
        micro_batch_num = self.user_args.global_batch_size // param.cost_model_args['dp'] // profile_args.mbs

        # 头尾处理不流水线切分约束
        head_min_num = 1
        end_min_num = 2
        # dp[i][j] i：block_num，j: stage_idx
        dp = [[StageData(num_npu_before=0, stage_time_max_min=float('inf'), num_layer_list=list(), stage_mem_max=0)]
              * (param.pp + 1) for _ in range(num_all_blocks + 1)]
        # 动规方程定义：前i个block划分为j个stage的所有方式中，最大time_cost的最小值
        dp[0][0] = StageData(num_npu_before=0, stage_time_max_min=0, num_layer_list=list(), stage_mem_max=0)

        for j in range(1, param.pp + 1):

            for i in range(1, num_all_blocks + 1):
                if i <= head_min_num:
                    # 约束一
                    continue

                for k in range(i - 1, -1, -1):
                    current_blocks = param.blocks[k: i]
                    # 约束二：
                    if j == param.pp and len(current_blocks) <= end_min_num:
                        continue

                    # 使用j-1，提前固定乘数
                    num_fwd_act = TinkerCostModel.get_num_fwd_act(param.pp, j - 1, micro_batch_num)
                    current_stage_mem = TinkerCostModel.get_stage_mem_cost(current_blocks, num_fwd_act)
                    # 使用stage对应内存上限判断当前是否可以提前退出
                    if current_stage_mem >= memory_limits[j - 1]:
                        # 倒序，可以break
                        break
                    # 计算第j个stage的时间
                    current_max_status = dp[k][j - 1]
                    num_npu_before, time_cost, _, _ = self.cost_model.get_stage_status(
                        current_blocks, current_max_status.num_npu_before, j == 1, j == param.pp
                    )
                    # 当前最佳的切分方式
                    current_max_time_cost = max(dp[k][j - 1].stage_time_max_min, time_cost)
                    current_max_mem_cost = max(dp[k][j - 1].stage_mem_max, current_stage_mem)
                    if current_max_time_cost < dp[i][j].stage_time_max_min:
                        idx_list = dp[k][j - 1].num_layer_list
                        current_list = idx_list.copy()
                        current_list.append(k)
                        dp[i][j] = StageData(num_npu_before=num_npu_before, stage_time_max_min=current_max_time_cost,
                                             num_layer_list=current_list, stage_mem_max=current_max_mem_cost)

        best_result = dp[num_all_blocks][param.pp]
        if not best_result.num_layer_list:
            return None
        # 根据分割点，计算划分区间
        points = best_result.num_layer_list
        points.append(num_all_blocks)
        dynamic_stage_intervals = list()
        for i in range(param.pp):
            start_idx = points[i]
            end_idx = points[i + 1]
            dynamic_stage_intervals.append((start_idx, end_idx - 1))
        return dynamic_stage_intervals


def initialize(args):
    # 使用 exist_ok=True 参数，这样如果目录已经存在，不会抛出 FileExistsError 异常
    os.makedirs(args.config_save_path, exist_ok=True)
    # 准备logger
    formatted_time = datetime.now(timezone(timedelta(hours=8))).strftime('%Y-%m-%d-%H-%M-%S')
    init_log(args.log_file, log_level=logging.INFO)
    LOGGER.info(
        f"[LOG][SEARCH]({formatted_time}) start searching for {args.model_name}, {args.model_size}, {args.num_nodes}"
        f" nodes * {args.num_npus_per_node} NPUs.")


def run(args: argparse.Namespace):
    if args.mode != 'all' and args.mode != 'search':
        return
    start_time = time.time()
    load_infos(args)
    preprocess_args(args)
    initialize(args)
    print_args(args)
    # 1. 实例化CostModel
    cost_model = TinkerCostModel(args)
    optimizer = ModelLinkOptimizer(cost_model=cost_model, user_args=args)
    optimizer.optimize()
    end_time = time.time()
    LOGGER.info(f"[TOTAL TIME] {end_time - start_time} s.")
