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

from msprobe.base import SIZE_1M, BaseComponent, Component
from msprobe.common.dirs import DirPool
from msprobe.utils.constants import CfgConst, CompConst, DumpConst, MsgConst, PathConst
from msprobe.utils.env import evars
from msprobe.utils.exceptions import MsprobeException
from msprobe.utils.log import logger
from msprobe.utils.path import is_enough_disk_space
from msprobe.utils.toolkits import run_subprocess, seed_all


@Component.register(CompConst.ATB_ACTUATOR_COMP)
class AtbActuatorComp(BaseComponent):
    def __init__(self, priority, dump_path, **kwargs):
        super().__init__(priority)
        self.dump_path = dump_path
        self.task = kwargs.get("task", CfgConst.TASK_STAT)
        self.dump_level = kwargs.get("dump_level", [CfgConst.LEVEL_KERNEL])
        self.step = kwargs.get("step", [])
        self.rank = kwargs.get("rank", [])
        self.seed = kwargs.get("seed")
        self.log_level = kwargs.get("log_level")
        self.summary_mode = kwargs.get("summary_mode", CfgConst.TASK_STAT)
        self.buffer_size = kwargs.get("buffer_size", SIZE_1M)
        self.data_mode = kwargs.get("data_mode", ["all"])
        self.dump_extra = kwargs.get("dump_extra", [])
        self.op_id = kwargs.get("op_id", [])
        self.op_name = kwargs.get("op_name", [])
        self.exec = kwargs.get("exec", [])

    def activate(self, *args, **kwargs):
        self.set_env_vars()
        self.execute_dump()

    def set_env_vars(self):
        self._set_dump_path()
        self._set_task()
        self._set_dump_level()
        self._set_step()
        self._set_rank()
        self._set_seed()
        self._set_log_level()
        self._set_summary_mode()
        self._set_buffer_size()
        self._set_data_mode()
        self._set_dump_extra()
        self._set_op_id()
        self._set_op_name()
        logger.info("The ATB dump parameters have been set.")

    def execute_dump(self):
        if not is_enough_disk_space(DirPool.get_msprobe_dir(), PathConst.SIZE_2G):
            raise MsprobeException(
                MsgConst.RISK_ALERT, "Please reserve at least 2GB of disk space for saving dump data."
            )
        run_subprocess(self.exec)

    def _set_dump_path(self):
        evars.set(DumpConst.ENVVAR_LINK_DUMP_PATH, self.dump_path)

    def _set_task(self):
        evars.set(DumpConst.ENVVAR_LINK_DUMP_TASK, self.task)

    def _set_dump_level(self):
        evars.set(DumpConst.ENVVAR_LINK_DUMP_LEVEL, ",".join(self.dump_level))

    def _set_step(self):
        evars.set(DumpConst.ENVVAR_LINK_STEP, ",".join([str(i) for i in self.step]))

    def _set_rank(self):
        evars.set(DumpConst.ENVVAR_LINK_RANK, ",".join([str(i) for i in self.rank]))

    def _set_seed(self):
        if self.seed:
            seed_all(self.seed, mode=True, rm_dropout=False)

    def _set_log_level(self):
        evars.set(DumpConst.ENVVAR_LINK_LOG_LEVEL, logger.get_level_id(self.log_level))

    def _set_summary_mode(self):
        evars.set(DumpConst.ENVVAR_LINK_SUMMARY_MODE, self.summary_mode)

    def _set_buffer_size(self):
        evars.set(DumpConst.ENVVAR_LINK_BUFFER_SIZE, self.buffer_size)

    def _set_data_mode(self):
        evars.set(DumpConst.ENVVAR_LINK_DATA_MODE, ",".join(self.data_mode))

    def _set_dump_extra(self):
        options = {
            "child_op": DumpConst.ENVVAR_LINK_SAVE_CHILD_OP,
            "tiling": DumpConst.ENVVAR_LINK_SAVE_TILING,
            "cpu_profiling": DumpConst.ENVVAR_LINK_SAVE_CPU_PROFILING,
            "kernel_info": DumpConst.ENVVAR_LINK_SAVE_KERNEL_INFO,
            "op_info": DumpConst.ENVVAR_LINK_SAVE_OP_INFO,
            "param": DumpConst.ENVVAR_LINK_SAVE_PARAM,
            "debug_tensor": DumpConst.ENVVAR_LINK_SAVE_DEBUG_TENSOR,
        }
        for key, env_var in options.items():
            evars.set(env_var, "1" if key in self.dump_extra else "0")

    def _set_op_id(self):
        evars.set(DumpConst.ENVVAR_LINK_SAVE_TENSOR_IDS, ",".join([str(i) for i in self.op_id]))

    def _set_op_name(self):
        evars.set(DumpConst.ENVVAR_LINK_SAVE_TENSOR_RUNNER, ",".join([str(i).lower() for i in self.op_name]))
