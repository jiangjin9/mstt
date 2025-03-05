# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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
from collections import defaultdict
from typing import Dict, List, Set, Optional

from msprobe.core.common.log import logger
from msprobe.pytorch.nan_analyse.api_info import APIInfo
from msprobe.pytorch.nan_analyse.pre_process_dump_data import process_on_all_ranks
from msprobe.pytorch.nan_analyse.utils import singleton


MAX_RECURSIVE_DEPTH = 100


def __is_send_op(op_name: str) -> bool:
    if op_name.startswith('Distributed.') and 'send.' in op_name:
        return True
    return False


def __is_recv_op(op_name: str) -> bool:
    if op_name.startswith('Distributed.') and 'recv.' in op_name:
        return True
    return False


def _is_first_send_op(op_name: str) -> bool:
    if __is_send_op(op_name) and 'send.0' in op_name:
        return True
    return False


def _is_first_recv_op(op_name: str) -> bool:
    if __is_recv_op(op_name) and 'recv.0' in op_name:
        return True
    return False


@singleton
class PPAnalyzer:
    def __init__(self, rank_data: Dict[int, dict]):
        # 初始化rank_to_data字典，rank_id --> dump_data
        self.rank_to_data = rank_data
        self.rank_to_stage = {}  # 存储rank对应的pipeline stage
        self.send_recv_pairs = defaultdict(list)  # 存储send-recv配对信息

    @staticmethod
    def _find_start_ranks(rank_graph: Dict[int, Set[int]]) -> List[int]:
        """找到没有入边的rank（pipeline的起始rank）"""
        all_ranks = set(rank_graph.keys())
        target_ranks = set()
        for ranks in rank_graph.values():
            target_ranks.update(ranks)
        return list(all_ranks - target_ranks)

    @staticmethod
    def _get_target_rank(op_info: APIInfo) -> Optional[int]:
        """从send操作中提取目标rank"""
        kwargs = op_info.input_kwargs
        if 'dst' in kwargs:
            return int(kwargs['dst'].get('value'))
        return None

    @staticmethod
    def _get_source_rank(op_info: APIInfo) -> Optional[int]:
        """从recv操作中提取源rank"""
        kwargs = op_info.input_kwargs
        if 'src' in kwargs:
            return kwargs['src'].get('value')
        return None

    def get_pp_stages(self) -> Dict[int, List[int]]:
        """获取每个stage包含的ranks"""
        stages = defaultdict(list)
        for rank, stage in self.rank_to_stage.items():
            stages[stage].append(rank)
        return dict(stages)

    def analyze(self):
        self.analyze_send_recv()
        self.determine_pp_stages()

    def analyze_send_recv(self):
        """分析所有rank的send和recv操作"""
        rank_data = self.rank_to_data
        for cur_rank, data in rank_data.items():
            self._analyze_cur_rank(cur_rank, data)

    def determine_pp_stages(self):
        """确定每个rank属于哪个pipeline stage"""
        # 构建rank之间的依赖关系图
        rank_graph = defaultdict(set)
        for rank, pairs in self.send_recv_pairs.items():
            for op_type, other_rank in pairs:
                if op_type == 'send':
                    rank_graph[rank].add(other_rank)

        # 没有send、recv操作，所有的rank属于同一个stage
        if not rank_graph:
            all_ranks = set(self.rank_to_data.keys())
            for rank in all_ranks:
                self.rank_to_stage[rank] = 0
            return

        # 使用拓扑排序确定stage
        visited = set()

        def dfs(rank_id: int, stage: int):
            if stage >= MAX_RECURSIVE_DEPTH:
                raise ValueError("Recursive depth exceeds the limit")

            if rank_id in visited:
                return
            visited.add(rank_id)
            self.rank_to_stage[rank_id] = stage

            # 遍历所有下一个rank
            for next_rank in rank_graph[rank_id]:
                dfs(next_rank, stage + 1)

        # 找到起始rank（入度为0的节点）为首个PP stage
        start_ranks = self._find_start_ranks(rank_graph)
        for start_rank in start_ranks:
            dfs(start_rank, 0)

    def _analyze_cur_rank(self, cur_rank: int, data: Dict[str, APIInfo]):
        if not data:
            return

        for op_name, op_info in data.items():
            if _is_first_send_op(op_name):
                target_rank = self._get_target_rank(op_info)
                if target_rank is None or target_rank < cur_rank:  # 仅添加大于cur_rank的send操作，保证所有都是前向
                    continue
                self.send_recv_pairs[cur_rank].append(('send', target_rank))

            # 不采集rcv的通信算子,仅仅从send数据分析,rcv算子用于做validation
            elif _is_first_recv_op(op_name):
                source_rank = self._get_source_rank(op_info)
                if source_rank is None:
                    continue


def main():
    file_path = 'test_data/send_recv'
    data = process_on_all_ranks(file_path)

    # 分析pp stage
    analyzer = PPAnalyzer(data)
    analyzer.analyze()

    pp_stages = analyzer.get_pp_stages()

    logger.info("Pipeline Parallel Stages:")
    for stage, ranks in sorted(pp_stages.items()):
        logger.info(f"Stage {stage}: Ranks {sorted(ranks)}")


if __name__ == "__main__":
    main()
