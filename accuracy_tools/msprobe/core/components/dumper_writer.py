# Copyright (c) 2025-2025 Huawei Technologies Co., Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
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

from inspect import stack

from msprobe.base import Component, ConsumerComp
from msprobe.common.dirs import DirPool
from msprobe.common.stat import DataStat
from msprobe.core.base import RankDirFile, SaveTensor
from msprobe.utils.constants import CfgConst, CompConst, DumpConst
from msprobe.utils.io import save_json
from msprobe.utils.log import logger
from msprobe.utils.path import join_path

_STACK_FILTER_PATH = ["msprobe/core", "msprobe/base", "msprobe/common", "msprobe/utils", "torch/nn/modules/module.py"]
_WITHOUT_CALL_STACK = "The call stack retrieval failed."


class DumpJson(RankDirFile):
    def __init__(self, buffer_size, task, level, framework, summary_mode):
        super().__init__(buffer_size)
        self.cache_file = {}
        self._init(task=task, level=level, framework=framework)
        self.summary_mode = summary_mode

    def update_stat(self, node_name=None, in_out=None, args_name=None, npy_data=None):
        if node_name not in self.cache_file[DumpConst.DATA]:
            self.cache_file[DumpConst.DATA][node_name] = {}
        self._update_dump_json(
            self.cache_file[DumpConst.DATA][node_name],
            in_out,
            {**{"data_name": args_name}, **DataStat.collect_stats_for_numpy(npy_data, self.summary_mode)},
        )

    def _save(self):
        dump_json_path = join_path(self.rank_dir, DumpConst.DUMP_JSON)
        save_json(self.cache_file, dump_json_path, indent=4)

    def _init(self, **kwargs):
        self.cache_file.update(
            {
                CfgConst.TASK: kwargs.get("task", None),
                CfgConst.LEVEL: kwargs.get("level", None),
                CfgConst.FRAMEWORK: kwargs.get("framework", None),
                DumpConst.DUMP_DATA_DIR: kwargs.get(DumpConst.DUMP_DATA_DIR, None),
                DumpConst.DATA: {},
            }
        )

    def _update_dump_json(self, dump_dic, in_out, kwargs: dict):
        if in_out not in dump_dic:
            dump_dic[in_out] = []
        dump_dic.get(in_out).append(kwargs)
        self.cover(dump_dic)


class StackJson(RankDirFile):
    def __init__(self, buffer_size):
        super().__init__(buffer_size)
        self.cache_file = {}

    @staticmethod
    def _call_stack(name: str):
        try:
            _stack = stack()[:5]
        except Exception as e:
            logger.warning(f"The call stack of {name} failed to retrieve, {e}.")
            _stack = None
        stack_str = []
        if _stack:
            for _, path, line, func, code, _ in _stack:
                if not code:
                    continue
                if any(filter_path in path for filter_path in _STACK_FILTER_PATH):
                    continue
                stack_line = f"File {path}, line {str(line)}, in {func}, \n {code[0].strip()}"
                stack_str.append(stack_line)
        else:
            stack_str.append(_WITHOUT_CALL_STACK)
        stack_info = {name: stack_str}
        return stack_info

    def update_stack(self, name):
        self.cache_file.update(self._call_stack(name))
        self.cover(self.cache_file)

    def _save(self):
        stack_json_path = join_path(self.rank_dir, DumpConst.STACK_JSON)
        save_json(self.cache_file, stack_json_path, indent=4)


@Component.register(CompConst.DUMP_WRITER_COMP)
class DumpWriterComp(ConsumerComp):
    def __init__(self, priority, task, level, framework, summary_mode, strategy, buffer_size: int, dir_pool: DirPool):
        super().__init__(priority)
        self.net_output_nodes = None
        self.task = task
        self.dump_json = DumpJson(buffer_size, task, level, framework, summary_mode)
        self.stack_json = StackJson(buffer_size)
        self.strategy = strategy
        self.save_strategy = SaveTensor.get(strategy)()
        self.dir_pool = dir_pool
        self.add_path()

    def add_path(self):
        self.dump_json.add_rank_dir(self.dir_pool.rank_dir)
        self.stack_json.add_rank_dir(self.dir_pool.rank_dir)
        if self.task == CfgConst.TASK_TENSOR:
            self.save_strategy.add_tensor_dir(self.dir_pool.tensor_dir)

    def consume(self, packages):
        if self.task == CfgConst.TASK_TENSOR and not self.dump_json.cache_file.get(DumpConst.DUMP_DATA_DIR):
            self.dump_json.cache_file[DumpConst.DUMP_DATA_DIR] = self.dir_pool.get_tensor_dir()
        received_data = packages[0][1]
        sealed_data, self.net_output_nodes = received_data
        self.write(sealed_data)
        return

    def write(self, sealed_data):
        if self.strategy == DumpConst.NPY_FORMAT:
            # Input sealed_data is a list, specifically: node_name, in_or_out, args_name, i, npy_data
            self.dump_json.update_stat(sealed_data[0], sealed_data[1], sealed_data[2], sealed_data[4])
        if self.task == CfgConst.TASK_TENSOR:
            if DumpConst.INPUT in sealed_data[1]:
                self.save_strategy.save_tensor_data(sealed_data[0], sealed_data[2], sealed_data[4])
            elif DumpConst.OUTPUT in sealed_data[1]:
                self.save_strategy.save_tensor_data(sealed_data[0], sealed_data[2], sealed_data[4])
            else:
                self.save_strategy.save_tensor_data(sealed_data[0], sealed_data[2], sealed_data[4])

    def finalize(self):
        if self.net_output_nodes:
            save_json(self.net_output_nodes, join_path(self.dir_pool.get_model_dir(), DumpConst.NET_OUTPUT_NODES_JSON))
        self._flush_remaining_cache()

    def _flush_remaining_cache(self):
        self.dump_json.clear_cache()
        self.stack_json.clear_cache()
