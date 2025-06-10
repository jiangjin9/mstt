# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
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

import os
import json
import functools
from typing import Optional, Dict, List, Tuple

from acs_msprobe.tools.utils import get_current_rank
from acs_msprobe.dataset.process_group_dataset import SummaryItem, ProcessGroup, ProcessGroupCounter
from acs_msprobe.tools.log import logger
from acs_msprobe.dataset.base_dataset import Dataset
from acs_msprobe.tools import const as constant


class ProcessGroupMonitor:
    def __init__(self, process_group):
        self.process_group_counter = ProcessGroupCounter()
        self.process_group = process_group

    def collect(self, meta_info: Dict, api_info: Dict):
        """
        meta_info数据格式：
        {"type": "torch.distributed.ProcessGroup",
         "global_ranks": [ 0, 1, 2, 3],
         "group_id": 281471037097008}
        """
        process_group = ProcessGroup(group_id=meta_info.get(constant.TORCH_GROUP_ID, -1),
                                     global_ranks=meta_info.get(constant.TORCH_GROUP_RANKS, []) or
                                                  meta_info.get(constant.TORCH_GLOBAL_RANKS, []) or
                                                  meta_info.get("value", []))
        self.process_group_counter.update(process_group, api_info.get("rank"), api_info.get("api_name"))
        api_info['group'] = process_group


class SummaryDumpDataset(Dataset):

    def __init__(self, input_path, framework):
        super().__init__(input_path)
        self.framework: str = framework
        # 区分PyTorch和MindSpore的ProcessGroup字段名称
        self.process_group = constant.VALID_TORCH_GROUP if framework == constant.PYTORCH else None
        self.process_group_monitor = ProcessGroupMonitor(self.process_group)
        self.parse_all_ranks()

    @classmethod
    def from_args(cls, **kwargs) -> "SummaryDumpDataset":
        input_path: str = kwargs.get("input_path")
        framework: str = kwargs.get("framework", "pytorch")
        if input_path is None or not os.path.exists(input_path):
            raise TypeError("Missing input_path args.")
        if framework == "pytorch":
            logger.debug("Using msprobe pytorch json-format dataset.")
            cls.PROCESS_GROUP = "torch.distributed.ProcessGroup"
        else:
            raise ValueError(f"Only pytorch framework is supported in advisor mode currently, but got {framework}")
        return cls(input_path=input_path, framework=framework)

    def load_data_by_rank(self, rank_id: str):
        if rank_id not in self.dataset.keys():
            self.dataset[rank_id] = self.parse(os.path.join(self.input_path, rank_id), rank_id)

    def parse_all_ranks(self):
        def _cmp_rank(rank1: str, rank2: str):
            int_rank1 = get_current_rank(rank1)
            int_rank2 = get_current_rank(rank2)
            return 1 if int_rank1 > int_rank2 else -1

        if not os.path.isdir(os.path.join(self.input_path)):
            logger.error("Only directory is supported, please check your data path: %s.", self.input_path)
            return None

        dir_list = sorted([item for item in os.listdir(self.input_path) if item.startswith('rank')],
                          key=functools.cmp_to_key(_cmp_rank))
        for rank in dir_list:
            rank_int = get_current_rank(rank)
            self.dataset[rank_int] = self.parse(os.path.join(self.input_path, rank), rank_int)

    def _parse_dict_item(self, api_info, meta_info: Dict) -> Tuple[Optional[List], Optional[List]]:
        api_static_info = None
        api_meta_info = None
        dtype = meta_info.get("type")
        if "Max" not in meta_info.keys():
            if dtype in ["float", "int"]:
                # item类型
                value = meta_info.get("value")
                dtype = constant.DTYPE_CLASS_INT if dtype == "int" \
                    else constant.DTYPE_CLASS_FLOAT
                shape = '[]'
                api_meta_info = [dtype, shape]
                api_static_info = [value, value, value, value]
            elif dtype in self.process_group:
                self.process_group_monitor.collect(meta_info, api_info)
                self.GLOBAL_RANK_FLAG = True
        else:
            # Tensor类型
            api_meta_info = [dtype, meta_info.get("shape")]
            api_static_info = [meta_info.get("Max"), meta_info.get("Min"), meta_info.get("Mean"), meta_info.get("Norm")]
        return api_meta_info, api_static_info

    def _parse_list_object(self, api_info, api_name, meta_info_list: List) -> List:
        api_info_list = []
        for index, item in enumerate(meta_info_list):
            if item is None:
                continue
            api_name_with_index = api_name + f".{index}" if len(meta_info_list) > 1 else api_name
            api_meta_info, api_static_info = self._parse_dict_item(api_info, item)
            if api_static_info is not None:
                api_info_list.append((api_name_with_index, *api_meta_info, api_static_info))
        return api_info_list

    def _parse_args_object(self, api_info, api_name, meta_info_list: List) -> List:
        api_info_list = []
        for index, inp in enumerate(meta_info_list):
            if inp is None:
                continue
            if isinstance(inp, dict):
                inp = [inp]
            api_info_parsed_list = self._parse_list_object(api_info, api_name + f".{index}", inp)
            if len(api_info_parsed_list) > 0:
                api_info_list.append(api_info_parsed_list)
        return api_info_list

    def _parse_kwargs_object(self, api_info, api_name, meta_info_dict: Dict) -> List:
        api_info_list = []
        for key, value in meta_info_dict.items():
            if value is None:
                continue
            api_name_with_index = api_name + f".{key}"
            if not isinstance(value, dict) and not isinstance(value, list):
                raise ValueError

            if isinstance(value, dict):
                value = [value]
            api_info_parsed_list = self._parse_list_object(api_info, api_name_with_index, value)
            if len(api_info_parsed_list) > 0:
                api_info_list.append(api_info_parsed_list)
        return api_info_list

    def parse(self, rank_dir, rank: str) -> Optional[List]:
        api_list = []
        api_dump_pkl_path = os.path.join(rank_dir, constant.API_DUMP_JSON_FILE_NAME)
        if not os.path.exists(api_dump_pkl_path):
            return api_list
        # 优化：如果json文件过大，可以尝试使用流式读取
        with open(api_dump_pkl_path, "r") as f:
            content = json.load(f)
        index = 0
        for api_name, api_meta in content.get('data', {}).items():
            api_info = {}
            index += 1
            fwd_bwd_flag = constant.FORWARD_FLAG if constant.FORWARD_FLAG in api_name else constant.BACKWARD_FLAG
            api_info["api_name"] = api_name
            api_info["line"] = index
            api_info["rank"] = rank
            api_info[constant.INPUT_FLAG] = []
            api_info[constant.OUTPUT_FLAG] = []
            if fwd_bwd_flag == constant.FORWARD_FLAG:
                api_info_list = self._parse_args_object(api_info, api_name,
                                                        api_meta.get("input_args", {}))
                api_info[constant.INPUT_FLAG].extend(api_info_list)
                api_info_list = self._parse_kwargs_object(api_info, api_name,
                                                          api_meta.get("input_kwargs", {}))
                api_info[constant.INPUT_FLAG].extend(api_info_list)
                api_info_list = self._parse_args_object(api_info, api_name,
                                                        api_meta.get("output", []))
                api_info[constant.OUTPUT_FLAG].extend(api_info_list)
            elif fwd_bwd_flag == constant.BACKWARD_FLAG:
                # 兼容不同msprobe版本
                input_key = "grad_output" if "grad_output" in api_meta.keys() else "input"
                output_key = "grad_input" if "grad_input" in api_meta.keys() else "output"
                api_info_list = self._parse_args_object(api_info, api_name,
                                                        api_meta.get(output_key, []))
                api_info[constant.OUTPUT_FLAG].extend(api_info_list)
                api_info_list = self._parse_args_object(api_info, api_name,
                                                        api_meta.get(input_key, []))
                api_info[constant.INPUT_FLAG].extend(api_info_list)
            api_list.append(self.post_process(SummaryItem(**api_info)))
        return api_list

    @staticmethod
    def post_process(api_info: SummaryItem):
        if "npu_fusion_attention" in api_info.api_name:
            api_info.output = api_info.output[:3]

        if "__setitem__" in api_info.api_name and not api_info.output:
            api_info.output = api_info.input

        return api_info


class SummaryStackDataset(Dataset):
    def __init__(self, input_path, framework=None):
        super().__init__(input_path)
        self.framework = framework
        self.ranks = []
        self.stack_json_file = None
        self._raw_data = None

    def parse(self) -> Optional[Dict]:
        if not os.path.exists(self.stack_json_file):
            logger.warning("Fail to parse stack json file, because %s is not exist.", self.stack_json_file)
            return {}
        with open(self.stack_json_file, "r") as f:
            return json.load(f)

    def query(self, rank: int, api_name: str) -> Optional[str]:
        if rank not in self.ranks:
            self.ranks.append(rank)
            rank_path = "rank" + str(rank)
            if rank == 0 and os.path.exists(os.path.join(self.input_path, "rank", constant.API_STACK_JSON_FILE_NAME)):
                rank_path = "rank"
            logger.debug("Start to parse stack info in %s.", rank_path)

            self.stack_json_file = os.path.join(self.input_path, rank_path, constant.API_STACK_JSON_FILE_NAME)
            self._raw_data = self.parse()
        return self._raw_data.get(api_name) if self._raw_data is not None else None
