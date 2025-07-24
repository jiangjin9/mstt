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

from abc import ABC, abstractmethod

from msprobe.base import BaseComponent, Scheduler
from msprobe.common.validation import valid_task
from msprobe.utils.constants import CfgConst, CmdConst
from msprobe.utils.io import load_json
from msprobe.utils.toolkits import get_current_rank, register

_TASK_SERVICE_MAP = {CfgConst.TASK_STAT: CmdConst.DUMP, CfgConst.TASK_TENSOR: CmdConst.DUMP}


class Service:
    _services_map = {}

    def __init__(self, *args, **kwargs):
        cmd_namespace = kwargs.get("cmd_namespace")
        serv_name = kwargs.get("serv_name")
        if hasattr(cmd_namespace, CfgConst.CONFIG_PATH):
            if not kwargs.get(CfgConst.TASK):
                config = load_json(cmd_namespace.config_path)
                task = valid_task(config.get(CfgConst.TASK))
            else:
                task = valid_task(kwargs.get(CfgConst.TASK))
            serv_name = _TASK_SERVICE_MAP.get(task)
        self.service_class = self.get(serv_name)
        self.service_instance = self.service_class(*args, **kwargs)

    def __getattr__(self, name):
        return getattr(self.service_instance, name)

    @classmethod
    def register(cls, name):
        return register(name, cls._services_map)

    @classmethod
    def get(cls, name):
        return cls._services_map.get(name)


class BaseService(ABC):
    def __init__(self):
        self.comps = []
        self.current_step = 0
        self.scheduler = Scheduler()

    @property
    def is_skip(self):
        return False

    @property
    def current_rank(self):
        try:
            return int(get_current_rank())
        except Exception:
            return None

    @abstractmethod
    def construct(self):
        pass

    def start(self, *args, **kwargs):
        """
        Service startup workflow:
        1. Configure services (init_start).
        2. Build components (construct).
        3. Filter/prioritize components (ignore_actuator), then schedule execution.
        4. Schedule execution and cleanup.
        5. Post-processing (finalize_start).
        """
        if self.is_skip:
            return
        self.init_start()
        self.construct()
        for attr in self.__dict__.values():
            if isinstance(attr, BaseComponent) and (attr not in self.comps):
                self.comps.append(attr)
                self.ignore_actuator(attr)
        self.comps.sort(key=lambda x: x.priority)
        self.scheduler.add(self.comps)
        self.finalize_start()

    def init_start(self):
        pass

    def ignore_actuator(self, attr):
        pass

    def finalize_start(self):
        pass

    def step(self, *args, **kwargs):
        if self.is_skip:
            return
        self.current_step += 1

    def stop(self, *args, **kwargs):
        if self.is_skip:
            return
        self.scheduler.remove(self.comps)
        self.comps.clear()
