#  Copyright (c) 2025 Huawei Technologies Co., Ltd.
#  #
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================
import importlib
from abc import ABC, abstractmethod
from typing import Dict, Any, Type, List


class Task(ABC):
    @abstractmethod
    def get_name(self) -> str:
        pass

    @abstractmethod
    def add_task_parser(self, task_subparsers):
        pass

    @abstractmethod
    def collect_task_args(self, task_args) -> dict[str, Any]:
        pass

    @abstractmethod
    def execute(self, **kwargs) -> Dict[str, Any]:
        pass

    def database_required(self) -> bool:
        return True


_task_registry: Dict[str, Type[Task]] = {}
_task_module_name: List[str] = []

def register_task(task_cls: Type[Task]):
    task_instance = task_cls()
    task_name = task_instance.get_name()
    _task_registry[task_name] = task_cls
    return task_cls


def register_task_module(module_name: str):
    _task_module_name.append(module_name)


class TaskExecutor:
    def __init__(self):
        self.tasks: Dict[str, Any] = {}
        self._register_modules = set()

    def _ensure_tasks_loaded(self):
        for module_name in _task_module_name:
            if module_name not in self._register_modules:
                try:
                    importlib.import_module(module_name)
                    self._register_modules.add(module_name)
                except Exception as e:
                    print(e)
        for task_name, task_cls in _task_registry.items():
            if task_name not in self.tasks:
                self.register_task(task_cls())

    def register_task(self, task: Task):
        self.tasks[task.get_name()] = task

    def execute_task(self, task_name: str, task_args) -> Dict[str, Any]:
        self._ensure_tasks_loaded()
        if task_name not in self.tasks:
            return {
                'code': -1,
                'data': None,
                'message': 'Task not found'
            }
        task = self.tasks[task_name]
        if task.database_required():
            from configs.db import init_database
            if not init_database():
                print("数据库初始化失败，任务执行失败")
                return {
                    'code': -1,
                    'data': "数据库初始化失败，任务执行失败",
                    'message': "数据库初始化失败，任务执行失败"
                }
        args_dict = task.collect_task_args(task_args)
        return task.execute(**args_dict)

    def get_available_tasks(self) -> Dict[str, Task]:
        self._ensure_tasks_loaded()
        return self.tasks

task_executor = TaskExecutor()

register_task_module('tasks.impl.system_tasks')
register_task_module('tasks.impl.project_tasks')
