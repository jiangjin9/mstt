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
from dataclasses import dataclass

from typing import Dict, List, Union, Any

from msprobe.core.common.const import Const
from msprobe.core.overflow_check.filter import IgnoreFilter
from msprobe.pytorch.nan_analyse.utils import singleton, has_nan_inf, generate_hash


def is_comm_api_name_match(bench_api_name, cmp_api_name):
    if 'send' in bench_api_name and 'recv' in cmp_api_name:
        return True
    if 'recv' in bench_api_name and 'send' in cmp_api_name:
        return True
    return bench_api_name == cmp_api_name


@dataclass
class APIInfo:
    input_kwargs: Dict
    output_data: List[Dict]
    api_name: str
    torch_api_name: str
    input_args: List[Dict]
    call_index: int
    is_communication_op: bool

    cur_rank: int
    process_group_id = str

    def __init__(self, api_name, input_args=None, input_kwargs=None, output_data=None, call_index=0, cur_rank=None):
        self.input_kwargs = input_kwargs
        self.output_data = output_data
        self.api_name = api_name
        self.input_args = input_args
        self.call_index = call_index
        self.cur_rank = cur_rank
        self.torch_api_name = self.__extract_torch_api(self.api_name)
        self.is_communication_op = self.__is_communication_operators()
        self.pg, self.process_group_id = self.__generate_pg_id()

    def __eq__(self, other):
        if not self.is_communication_op or not other.is_communication_op:
            return False

        if not is_comm_api_name_match(self.torch_api_name, other.torch_api_name):
            return False

        if self.torch_api_name != other.torch_api_name:
            return False
        if self.process_group_id != other.process_group_id:
            return False
        return True

    @staticmethod
    def __extract_torch_api(api_name) -> str:
        """
        Process tensor api name to extract first two fields in lowercase.
        """
        # Empty string checking
        if not api_name.strip():
            return ""

        parts = api_name.split(Const.SEP)

        # Handle different cases based on number of parts
        if len(parts) == 0:
            return ""
        elif len(parts) == 1:
            return parts[0].lower()
        else:
            return Const.SEP.join(parts[:2]).lower()

    def __is_communication_operators(self) -> bool:
        # 定义通信算子的关键字，覆盖各种通信操作，如all_reduce, send, broadcast等
        # 从wrap文件中读取，先硬编码在文件中
        communication_keywords = [
            'send',  # send 算子
            'recv',  # recv 算子
            'broadcast',  # broadcast 算子
            'all_reduce',  # all_reduce 算子
            'reduce',  # reduce 算子
            'all_gather',  # all_gather 算子
            'gather',  # gather 算子
            'isend',  # isend 算子
            'irecv',  # irecv 算子
            'scatter',  # scatter 算子
            'reduce_scatter',  # reduce_scatter 算子
            '_reduce_scatter_base',  # _reduce_scatter_base 算子
            '_all_gather_base',  # _all_gather_base 算子
            'all_to_all_single',  # all_to_all_single 算子
            'all_to_all',  # all_to_all 算子
            'all_gather_into_tensor',  # all_gather_into_tensor 算子
            'reduce_scatter_tensor'  # reduce_scatter_tensor 算子
        ]

        # 是否以Distributed开头，并且算子名包含上述通信算子
        return (any(keyword in self.api_name for keyword in communication_keywords) or
                self.api_name.startswith('Distributed.'))

    def __generate_pg_id(self):
        if not self.is_communication_op:
            return None, None

        process_group: List[int] = []
        if 'send' in self.api_name:
            dst = int(self.input_kwargs.get('dst', {}).get('value'))
            process_group.extend([self.cur_rank, dst])
        elif 'recv' in self.api_name:
            src = int(self.input_kwargs.get('src', {}).get('value'))
            process_group.extend([src, self.cur_rank])
        else:
            process_group.extend(self.input_kwargs.get('group_ranks', []))

        # 暂时直接使用调用的次数，而忽略pg的匹配
        call_cnt = self.api_name.split('.')[-2]
        fmt = f'{call_cnt}_{str(process_group)}'

        return process_group, generate_hash(fmt)


@singleton
class AnomalyDetector:
    def __init__(self):
        self._filter = IgnoreFilter()

    @staticmethod
    def _has_anomaly(data: Union[Dict, Any]) -> bool:
        return has_nan_inf(data)

    def has_input_anomaly(self, api_data) -> bool:
        """检查输入是否有异常（包括args和kwargs）"""
        # args
        args_anomaly = any(self._has_anomaly(x) for x in api_data.input_args if isinstance(x, dict))
        # kwargs
        kwargs_anomaly = any(self._has_anomaly(x) for x in api_data.input_kwargs.values() if isinstance(x, dict))
        return args_anomaly or kwargs_anomaly

    def has_output_anomaly(self, api_data) -> bool:
        """检查输出是否有异常"""
        return any(self._has_anomaly(x) for x in api_data.output_data if isinstance(x, dict))

    def has_overflow(self, data: APIInfo) -> bool:
        # 输入输出不存在nan、inf，不存在溢出
        if not (self.has_input_anomaly(data) or self.has_output_anomaly(data)):
            return False
        # 是否真的溢出，并且对计算结果造成影响
        if self._filter.apply_filter(data):
            return False
        return True
