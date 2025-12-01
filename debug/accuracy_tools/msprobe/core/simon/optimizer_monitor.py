from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from msprobe.core.simon.base_monitor import BaseMonitor


class OptimizerMonitor(BaseMonitor, ABC):
    """
    Framework-agnostic optimizer monitor scaffold.

    Sub-classes must provide a backend OptimizerMon implementation via
    `build_backend`, and implement hook wiring/metric collection as needed.
    """

    def __init__(self) -> None:
        super().__init__()
        self.optimizer_mon = None  # framework-specific OptimizerMon
        self.param2name: Dict[Any, str] = {}
        self.name2param: Dict[str, Any] = {}
        self.params_have_main_grad: bool = False

    def set_config(self, config: Dict[str, Any]) -> None:
        normalized_config = config.get("optimizer", config) if isinstance(config, dict) else config
        super().set_config(normalized_config)
        if isinstance(normalized_config, dict):
            self.params_have_main_grad = bool(normalized_config.get("params_have_main_grad", False))
            self._configure_ops(normalized_config.get("ops"))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(model=model, optimizer=optimizer, **context)
        model = model or self._context.get("model")
        optimizer = optimizer or self._context.get("optimizer")
        if model is None or optimizer is None:
            raise ValueError("Model and optimizer must be provided to start OptimizerMonitor")
        if self.optimizer_mon is None:
            self.optimizer_mon = self.build_backend(optimizer)
        self._register_param_name(model)
        self.hook_optimizer(optimizer)

    def _register_param_name(self, model: Any) -> None:
        for name, param in model.named_parameters():
            self.param2name[param] = name
            self.name2param[name] = param

    @abstractmethod
    def build_backend(self, optimizer: Any):
        """
        Return a framework-specific OptimizerMon implementation.
        """

    @abstractmethod
    def hook_optimizer(self, optimizer: Any) -> None:
        """
        Wire pre/post step hooks or patch optimizer methods.
        """
