from typing import Any

from msprobe.core.simon.module_monitor import ModuleMonitor as _BaseModuleMonitor


class MindSporeModuleMonitor(_BaseModuleMonitor):
    """
    MindSpore 模块监控骨架，占位实现。

    具体 hook 注册与数据收集逻辑后续从
    mindspore.monitor.module_hook 中迁移。
    """

    def start(self, model: Any = None, **context: Any) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        raise NotImplementedError

    def collect(self):
        raise NotImplementedError

    def register_hook(self, module: Any, module_name: str) -> None:
        raise NotImplementedError
