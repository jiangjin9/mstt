from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, Iterable, Optional

import numpy as np

from msprobe.core.common.framework_adapter import FmkAdp


class BaseMonitorV2(ABC):
    """
    Minimal base class for v2 monitors.

    Compared to core.simon.BaseMonitor, this class is intentionally kept
    small so that higher-level policies live in dedicated components
    (framework, trainer, backends) instead of being mixed into the base.
    """

    DEFAULT_OPS: Dict[str, Callable[[Any], float]] = {
        "min": lambda t: FmkAdp.tensor_min(t),
        "max": lambda t: FmkAdp.tensor_max(t),
        "mean": lambda t: FmkAdp.tensor_mean(t),
        "norm": lambda t: FmkAdp.tensor_norm(t),
        "nans": lambda t: float(np.isnan(FmkAdp.asnumpy(t)).sum()),
    }

    def __init__(self) -> None:
        self.config: Dict[str, Any] = {}
        self._context: Dict[str, Any] = {}
        self._op_funcs: Dict[str, Callable[[Any], float]] = {}

    def set_config(self, config: Dict[str, Any]) -> None:
        if not isinstance(config, dict):
            raise TypeError("Monitor config must be a dictionary.")
        self.config = config
        self._configure_ops(config.get("ops") if isinstance(config, dict) else None)

    def set_context(self, **context: Any) -> None:
        self._context.update(context)

    def _configure_ops(self, ops: Optional[Iterable[str]] = None) -> None:
        ops = ops or self.DEFAULT_OPS.keys()
        self._op_funcs = {op: self.DEFAULT_OPS[op] for op in ops if op in self.DEFAULT_OPS}

    def _compute_stats(self, tensor: Any) -> Dict[str, float]:
        stats: Dict[str, float] = {}
        for op_name, op_func in self._op_funcs.items():
            try:
                stats[op_name] = float(op_func(tensor))
            except Exception:
                stats[op_name] = float("nan")
        return stats

    @abstractmethod
    def start(self, *args, **kwargs) -> None:
        pass

    @abstractmethod
    def stop(self) -> None:
        pass

