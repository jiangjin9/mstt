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

import csv
import glob
import logging
import math
import os
import sys
import time
import argparse
from collections import defaultdict
from dataclasses import dataclass, fields
from typing import Dict, List, Optional, Tuple, Union

sys.path.append("./")

from tinker.search.arguments import print_args, preprocess_args
from tinker.search.data import TaskParam, ParallelStrategy, Metrics
from tinker.utils.block_args import BlockArgs, BlockCost, DetailedInfo
from tinker.utils.profile_args import ProfileArgs
from tinker.utils.utils import load_infos, print_result
from tinker.utils.logger import LOGGER, init_log

FeaturesType = ProfileArgs
ProfileDataType = Dict[FeaturesType, Dict[str, float]]


class FixedValueDict:
    def __init__(self, fixed_value):
        self.fixed_value = fixed_value

    def __getitem__(self, key):
        return self.fixed_value

    def get(self, key, default=None):
        return self.fixed_value


class ProfiledData:
    def __init__(self):
        self._fwd = defaultdict(dict)  # type: ProfileDataType
        self._bwd = defaultdict(dict)  # type: ProfileDataType
        self._in = defaultdict(dict)  # type: ProfileDataType
        self._out = defaultdict(dict)  # type: ProfileDataType
        self._w = defaultdict(dict)  # type: ProfileDataType
        self._act = defaultdict(dict)  # type: ProfileDataType
        self._reserved_fwd = defaultdict(dict)  # type: ProfileDataType
        self._reserved_bwd = defaultdict(dict)  # type: ProfileDataType
        # 现在主要就用这玩意儿
        self._block_data = defaultdict(dict)  # type: Dict[FeaturesType, Dict[str, BlockCost]]

    def __repr__(self):
        return (f"ProfiledData(fwd={self._fwd}, bwd={self._bwd}, in={self._in}, out={self._out}, "
                f"w={self._w}, act={self._act}, reserved_fwd={self._reserved_fwd}, reserved_bwd={self._reserved_bwd})")

    @staticmethod
    def _get_data(datas: ProfileDataType, features: FeaturesType, block_name="") -> Union[Dict, FixedValueDict, float]:
        if features not in datas:
            # 报错中断raise KeyError(f"feature {features} not in profiled data")
            LOGGER.info(f"feature {features} not in profiled data, using 10000000.0")
            if block_name:
                return 20000000.0
            return FixedValueDict(20000000.0)
        if block_name:
            return datas[features][block_name]
        return datas[features]

    def add_data(self, data: Tuple[float, ...], features: FeaturesType, block_name: str):
        self._block_data[features][block_name] = BlockCost(*data)

        (self._fwd[features][block_name],
         self._bwd[features][block_name],
         self._in[features][block_name],
         self._out[features][block_name],
         self._w[features][block_name],
         self._act[features][block_name],
         self._reserved_fwd[features][block_name],
         self._reserved_bwd[features][block_name]) = data

    def add_data_from_csv(self, file_path: str, profile_args: ProfileArgs):
        with open(file_path, 'r') as f:
            src_data = csv.reader(f)
            _ = next(src_data)  # 跳过表头
            for row in src_data:
                block_name = row[0]
                data = tuple(float(data) for data in row[1:])
                self.add_data(data, profile_args, block_name)

    def get_data_by_args(self, profiled_args: ProfileArgs):
        return self._block_data[profiled_args]

    def get_profiled_args_list(self) -> List[FeaturesType]:
        return list(self._block_data.keys())

    def get_block_names(self):
        """返回"""
        for block_data in self._block_data.values():
            if isinstance(block_data, dict):
                return list(block_data.keys())

        return []


@dataclass
class BlockNames:
    """需要与block_profiler打配合，有点不好"""
    pre: str
    block: str
    post1: str
    post2: str


class TinkerCostModel:
    def __init__(self, args):
        self._band_data_ready = None
        self._block_data_ready = None
        self.profiled_data = ProfiledData()
        # todo 考虑把读数据的模块单独提一个类，或者相关read逻辑放进 ProfiledData
        self._read_block_time(args.profiled_data_path)
        self.inter_band = None  # type: Optional[List[float]]
        self.intra_band = None  # type: Optional[List[float]]
        self._read_band_time(args.profiled_data_path)
        self.block_names = BlockNames(*self.profiled_data.get_block_names())
        # 剔除transformer block块后的其余块个数
        self.num_other_block = len(fields(self.block_names)) - 1
        self.num_procs_per_node = args.num_npus_per_node
        self.args = args

    @property
    def _data_ready(self):
        return self._band_data_ready and self._block_data_ready

    @staticmethod
    def calc_reserved_mem_costs(pp: int, blocks: List[BlockArgs]) -> List[float]:
        """
        为每个stage内存加上额外的reserved部分(内存碎片导致)，当前策略为
        1. 含头处理的stage: blocks[0].bwd_reserved
        2. 含尾处理的stage: 尾处理峰值工作内存，`blocks[-1].data.act + blocks[-1].fwd_reserved`
        3. 其他stage: blocks[1].bwd_reserved * 2
        4. 若含头又含尾，则: max(blocks[0].bwd_reserved, blocks[-1].fwd_reserved)
        """
        reserved_mem_costs = []
        first_stage_mem_reserved = blocks[0].data.bwd_reserved
        last_stage_mem_reserved = blocks[-1].data.fwd_reserved + blocks[-1].data.act
        other_stage_mem_reserved = blocks[1].data.bwd_reserved * 2
        if pp == 1:
            reserved_mem_costs.append(max(first_stage_mem_reserved, last_stage_mem_reserved))
            return reserved_mem_costs

        reserved_mem_costs.append(first_stage_mem_reserved)
        for _ in range(1, pp - 1):
            reserved_mem_costs.append(other_stage_mem_reserved)
        reserved_mem_costs.append(last_stage_mem_reserved)
        return reserved_mem_costs

    @staticmethod
    def get_num_fwd_act(pp: int, stage: int, micro_batch_num: int) -> int:
        """
        给出指定stage做1F1B调度时需保存的峰值前向激活值份数

        :param pp: 本次训练流水线并行度，也即总流水线stage数量
        :param stage: 当前stage序号，首stage序号为0
        :param micro_batch_num: 在流水线上的微批个数，即gbs // dp // mbs
        :return: 该stage需爆粗你的峰值前向激活值份数
        """
        return min(pp - stage, micro_batch_num)

    @staticmethod
    def get_stage_mem_cost(current_blocks, num_fwd_act):
        """
        计算stage的内存开销
        """
        mem_cost = 0
        head_block = current_blocks[0]
        head_block.is_first = True
        for block in current_blocks:
            block.num_fwd_act = num_fwd_act
            mem_cost += block.block_mem()

        # 重计算开销
        mem_cost += TinkerCostModel.calc_recompute_mem(current_blocks)
        head_block.is_first = False
        return mem_cost

    @staticmethod
    def calc_recompute_mem(blocks: List[BlockArgs]):
        recompute_work_block = max(blocks, key=lambda x: x.data.act if x.recompute else 0)
        recompute_work_mem = recompute_work_block.data.act if recompute_work_block.recompute else 0

        return recompute_work_mem

    @staticmethod
    def get_pp_range(num_npus, num_layers, p_args: ProfileArgs):
        for pp in range(1, min(num_layers, num_npus) + 1):
            if num_npus % (p_args.npu_used * pp) == 0 and num_npus // p_args.tp // pp >= p_args.ep:
                yield pp

    @staticmethod
    def _read_band_file(file_path: str):
        with open(file_path) as f:
            src_data = csv.reader(f)
            _ = next(src_data)
            row = next(src_data)
            return [float(band) for band in row]

    @staticmethod
    def _refresh_blocks(param):
        for block in param.blocks:
            block.num_fwd_act = None
            block.is_first = False

    def node_comm_time(self, data_size, inter_node=True):
        """返回用于计算p2p通信时间的通信时间 inter_node用于指定是否节点间通信 向下取整到2的幂次"""
        if not self._band_data_ready:
            raise RuntimeError("band data not ready yet, run `_read_band_time` first.")
        if data_size < 0:
            raise ValueError(f'communicate data size invalid: {data_size} <= 0')
        if data_size == 0:
            # todo 这个情况，得区分：是不存在通信，还是有一个空通信。前者取0，后者取传包最小时间
            return 0
        bands = self.inter_band if inter_node else self.intra_band
        index = int(math.log(data_size, 2))
        if index >= 1:
            index -= 1
        if index >= len(bands):
            band = bands[-1] * 0.001
        else:
            band = bands[index] * 0.001
        return data_size / band

    def p2p_comm_time(self, block_args: BlockArgs, num_npu_before: int, head=False, tail=False):
        if not head and not tail:
            raise ValueError("When calculate p2p communicate time, either head or tail should be set to True")
        comm_size = block_args.data.in_size if head else block_args.data.out_size
        is_cross_nodes = num_npu_before % self.num_procs_per_node == 0 and num_npu_before
        comm_time = self.node_comm_time(comm_size, is_cross_nodes)
        return comm_time

    def get_profile_arg_list(self) -> List[ProfileArgs]:
        return self.profiled_data.get_profiled_args_list()

    def get_block_args(self, block_name: str, profiled_args: ProfileArgs) -> BlockArgs:
        data = self.profiled_data.get_data_by_args(profiled_args)
        if block_name not in data:
            raise KeyError(f"{block_name} is not defined in profiled_data")
        block_data = data[block_name]
        return BlockArgs(self.args, profiled_args, block_data)

    def init_blocks(self, profile_args: ProfileArgs, num_layers: int) -> List[BlockArgs]:
        """当前就是头处理 + 若干个block + 尾处理，调用时机确定 ProfileArgs 之后"""
        # 头处理块
        block_list = [self.get_block_args(self.block_names.pre, profile_args)]  # type: List[BlockArgs]
        # transformer block
        block_list.extend([self.get_block_args(self.block_names.block, profile_args) for _ in range(num_layers)])
        # 尾处理块
        block_list.append(self.get_block_args(self.block_names.post1, profile_args))
        block_list.append(self.get_block_args(self.block_names.post2, profile_args))
        # transformer block 注入仅使用一次的 attention_mask 尺寸
        attention_mask_mem = self.args.seq_length * self.args.seq_length / 1024.0 / 1024.0
        for block in block_list[1:-2]:
            block.attention_mask_mem = attention_mask_mem
        return block_list

    def get_stage_status(self, current_blocks, num_npu_before, is_first_stage, is_last_stage):
        time_cost = 0
        head_block = current_blocks[0]
        tail_block = current_blocks[-1]
        for block in current_blocks:
            time_cost += block.block_time()

        # 头尾通信开销
        input_comm = 0 if is_first_stage else self.p2p_comm_time(head_block, num_npu_before, head=True)
        num_npu_before += head_block.num_npu_block
        outpout_comm = 0 if is_last_stage else self.p2p_comm_time(tail_block, num_npu_before, tail=True)
        time_cost += input_comm + outpout_comm
        return num_npu_before, time_cost, input_comm, outpout_comm

    def calculate_cost(self, param: TaskParam, pp_stage_block_intervals: list, detail=False):
        if detail:
            detail_infos = []
        time_costs = []
        mem_costs = []
        num_npu_before = 0
        profile_args = param.blocks[0].profile_args
        micro_batch_num = self.args.global_batch_size // param.cost_model_args['dp'] // profile_args.mbs
        # 提前计算各stage因内存碎片而产生的reserved内存峰值
        reserved_mem_costs = TinkerCostModel.calc_reserved_mem_costs(param.pp, param.blocks)
        # 逐 pp stage 计算时空开销
        for p in range(param.pp):
            if detail:
                LOGGER.debug(f'stage {p}'.center(80, '='))
                detailed_info = DetailedInfo()
                detail_infos.append(detailed_info)
            time_cost, mem_cost = 0, 0
            head_idx, tail_idx = pp_stage_block_intervals[p]
            head_block, tail_block = param.blocks[head_idx], param.blocks[tail_idx]
            # 首block属性更改
            head_block.is_first = True
            # 逐block计算性能
            # TODO 这里看看能否调用 get_stage_status，主要是函数过大
            for block_idx in range(head_idx, tail_idx + 1):
                block = param.blocks[block_idx]
                block.num_fwd_act = TinkerCostModel.get_num_fwd_act(param.pp, p, micro_batch_num)
                mem_cost += block.block_mem()
            num_npu_before, time_cost, input_comm, output_comm = self.get_stage_status(
                param.blocks[head_idx: tail_idx + 1], num_npu_before, p == 0, p == param.pp - 1)
            # 头尾通信开销
            input_comm = self.p2p_comm_time(head_block, num_npu_before, head=True)
            num_npu_before += head_block.num_npu_block
            output_comm = self.p2p_comm_time(tail_block, num_npu_before, tail=True)
            time_cost += input_comm + output_comm

            # stage 重计算内存、内存碎片
            recompute_mem = TinkerCostModel.calc_recompute_mem(param.blocks[head_idx:tail_idx + 1])
            mem_cost += recompute_mem
            mem_cost += reserved_mem_costs[p]
            time_costs.append(time_cost)
            mem_costs.append(mem_cost)
            if detail:
                for block_idx in range(head_idx, tail_idx + 1):
                    block = param.blocks[block_idx]
                    _ = block.block_time(detail=detail, detail_info=detailed_info)
                    _ = block.block_mem(detail=detail, detail_info=detailed_info)
                detailed_info.set_and_print(input_comm, output_comm, recompute_mem, reserved_mem_costs[p], mem_cost)
                LOGGER.debug(f'stage {p} total Memory: {mem_cost:.3f} MB')

        bubble_time = sum(time_costs)
        profile_args = param.blocks[0].profile_args
        micro_batch_num = self.args.global_batch_size // param.cost_model_args['dp'] // profile_args.mbs
        time_costs = [bubble_time + (micro_batch_num - 1) * stage_time for stage_time in time_costs]
        if detail:
            # 输出时间仿真器细分数据
            LOGGER.debug(f'Time Cost with Bubble'.center(80, '='))
            LOGGER.debug(f'Sum(unit time): {bubble_time / 1000:.3f} ms')
            for time_cost, detail_info in zip(time_costs, detail_infos):
                detail_info.print_time(bubble_time, micro_batch_num, time_cost)
        # 参数还原，避免后续影响
        self._refresh_blocks(param)
        return time_costs, mem_costs

    def _read_block_time(self, data_path: str):
        """基于profiler，生成searcher参数范围；或者直接基于每个tp sp mbs [ep]，去衍化dp pp zero"""
        for file_path in glob.glob(os.path.join(data_path, '*.csv')):
            # 获取文件名（不包括后缀）
            filename_without_suffix = os.path.splitext(os.path.basename(file_path))[0]
            # todo 尝试优化此处`p2p`硬编码
            if "p2p" in filename_without_suffix:
                continue
            # 通过文件名获取对应并行策略
            profile_args = ProfileArgs.new_from_file_name(filename_without_suffix)
            self.profiled_data.add_data_from_csv(file_path, profile_args)
        self._block_data_ready = True

    def _read_band_time(self, data_path):
        # todo 当前p2p.csv的表头在读取数据时无用，且囿于2的幂次，考虑优化
        intra_band_file = os.path.join(data_path, "p2p_intra_node.csv")
        inter_band_file = os.path.join(data_path, "p2p_inter_node.csv")
        LOGGER.info(intra_band_file)
        LOGGER.info(inter_band_file)

        # 读取`节点内`带宽数据
        try:
            self.intra_band = self._read_band_file(intra_band_file)
        except FileNotFoundError:
            LOGGER.error(f"intra-node bandwidth file is not found.")

        # 读取`节点间`带宽数据
        try:
            self.inter_band = self._read_band_file(inter_band_file)
        except FileNotFoundError:
            LOGGER.error(f"inter-node bandwidth file is not found, using intra-node bandwidth instead.")
            self.inter_band = self.intra_band

        if self.inter_band is None and self.intra_band is None:
            raise RuntimeError("Intra bandwidth and intra bandwidth file are required.")
        self._band_data_ready = True


def convert_to_pp_stage_block_idx(num_layer_list: List[int], num_all_blocks_len: int):
    """
    格式转换
    :param num_layer_list: 一种可能的划分方式, num_layer_list中的元素为每个stage的长度
    :param num_all_blocks_len: 加上头尾blocks的长度
    :return:
    """
    interval_layer_list = list()
    start_num = 1
    for stage_length in num_layer_list:
        interval_layer_list.append((start_num, start_num + stage_length - 1))
        start_num += stage_length
    # 处理首尾
    first_tuple = interval_layer_list[0]
    interval_layer_list[0] = (0, first_tuple[1])
    last_tuple = interval_layer_list[-1]
    interval_layer_list[-1] = (last_tuple[0], num_all_blocks_len - 1)
    return interval_layer_list


def run(args: argparse.Namespace):
    if args.mode != 'simulate':
        return
    # 这个入口设置成debug
    init_log(None, logging.DEBUG)
    start_time = time.time()
    preprocess_args(args)
    load_infos(args)
    print_args(args)
    # 1. 实例化CostModel
    cost_model = TinkerCostModel(args)
    # 2. 从观测数据中用户指定的仿真所需数据 args -> pred_profiled_args
    pred_profiled_args = ProfileArgs(tp=args.simu_tp, sp=args.simu_sp, ep=args.simu_ep, mbs=args.micro_batch_size)
    # 3. 计算开销
    # 3.1 生成子图
    pred_blocks = cost_model.init_blocks(pred_profiled_args, args.num_layers)
    # 3.2 校验所给策略有效性
    remainder = args.num_npus_per_node % (args.simu_pp * pred_profiled_args.tp)
    if remainder != 0:
        raise ValueError(
            "incorrect num_npus={}, pp={}, tp={}, the former must be divided into the latter two.".format(
                args.num_npus_per_node, args.simu_pp, pred_profiled_args.tp
            ))
    # 3.3 计算DP LBS，打包CostModel变量并刷新block
    npu_used = pred_profiled_args.tp * args.simu_pp
    if args.num_npus_per_node % npu_used:
        raise ValueError("num_npus cannot be evenly divided by the parallel strategy, check tp pp")
    dp = args.num_npus_per_node // npu_used
    local_batch_size = dp * pred_profiled_args.mbs
    if args.global_batch_size % local_batch_size:
        raise ValueError("incorrect gbs={}, dp={}, mbs={}, the former must be divided into the latter two.".format(
            args.global_batch_size, dp, args.mbs
        ))
    cost_model_args = dict(dp=dp, zero=args.zero, recompute=args.recompute)
    # 当前所有block统一cost_model_args，尤其是recompute
    for block in pred_blocks:
        block.update_cost_model_args(cost_model_args)
    # 头尾处理不做recompute
    for block in [pred_blocks[0], pred_blocks[-2], pred_blocks[-1]]:
        block.recompute = False

    # 3.4 转换pp切分num_layer_list
    split_way = list(map(int, args.num_layer_list.split(',')))
    intervals = convert_to_pp_stage_block_idx(split_way, len(pred_blocks))
    # 3.5 计算开销，传入detail开关
    task_param = TaskParam(pp=args.simu_pp, cost_model_args=cost_model_args, profiled_args=pred_profiled_args,
                           blocks=pred_blocks)
    strategy = ParallelStrategy(task_param.profiled_args.mbs, task_param.cost_model_args.get('dp'),
                                args.global_batch_size, task_param.pp,
                                task_param.profiled_args.tp, task_param.profiled_args.sp,
                                task_param.profiled_args.ep, task_param.cost_model_args['zero'],
                                task_param.cost_model_args['recompute'], task_param.profiled_args.is_moe,
                                args.num_layer_list)
    time_costs, mem_costs = cost_model.calculate_cost(task_param, intervals, args.detail)
    metrics = Metrics(time_costs, mem_costs, max(time_costs), max(mem_costs))
    print_result(args, (strategy, metrics))

    end_time = time.time()
    LOGGER.info(f"[TOTAL TIME] {end_time - start_time} s.")
