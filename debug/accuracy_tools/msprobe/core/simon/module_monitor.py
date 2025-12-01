from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

from msprobe.core.simon.base_monitor import BaseMonitor


class ModuleMonitor(BaseMonitor, ABC):
    """
    模块监控骨架。

    仅保留最小结构与数据流接口，具体业务逻辑
    将在后续从各框架 module_hook 实现中迁入。
    """

    def __init__(self) -> None:
        super().__init__()
        self._model: Optional[Any] = None
        self._hooks: List[Any] = []
        self._stats: List[Dict[str, Any]] = []

    @abstractmethod
    def start(self, model: Any = None, **context: Any) -> None:
        """
        启动模块监控，注册 hook 等。
        """

    @abstractmethod
    def stop(self) -> None:
        """
        停止模块监控，清理资源。
        """

    @abstractmethod
    def collect(self) -> Optional[Dict[str, Any]]:
        """
        收集一次监控数据，返回统一结构：
        {\"monitor\": str, \"rows\": List[Dict], ...}
        """

    @abstractmethod
    def register_hook(self, module: Any, module_name: str) -> None:
        """
        在具体框架模块上注册前/后向 hook。
        """

