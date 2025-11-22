import numpy as np
from typing import Any, Dict, Iterable, List, Optional, Tuple

from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.simon.base_monitor import BaseMonitor


def _iter_named_modules(model: Any) -> Iterable[Tuple[str, Any]]:
    """
    Lightweight named_modules abstraction that works for both torch and mindspore models.
    """
    if hasattr(model, "named_modules"):
        yield from model.named_modules()
    elif hasattr(model, "cells_and_names"):
        yield from model.cells_and_names()
    else:
        return


class ModuleMonitor(BaseMonitor):
    """
    Framework-agnostic module monitor.

    Sub-classes only need to implement `register_hook`, which wires the created
    hooks to the framework-specific module APIs.
    """

    def __init__(self):
        super().__init__()
        self._model: Optional[Any] = None
        self._hooks: List[Any] = []
        self._stats: List[Dict[str, Any]] = []
        self.ops: List[str] = []

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self._validate_config()
        self.ops = self.config["module"].get("ops", ["min", "max", "mean", "norm", "nans"])

    def _validate_config(self) -> None:
        if "module" not in self.config:
            raise ValueError("Config must contain 'module' section")
        module_config = self.config["module"]
        if "targets" not in module_config:
            raise ValueError("Module config must contain 'targets'")
        if not isinstance(module_config["targets"], list):
            raise ValueError("Targets must be a list")

    def start(self, model: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if self._model is not None:
            return
        model = model or self._context.get("model")
        if model is None:
            raise ValueError("Model must be provided to start ModuleMonitor")
        self._model = model
        self._register_hooks(model)

    def stop(self) -> None:
        if self._model is None:
            return
        for hook in self._hooks:
            try:
                hook.remove()
            except Exception:
                # Some MindSpore hooks may not support remove; ignore quietly.
                pass
        self._hooks.clear()
        self._model = None

    def collect(self) -> Optional[Dict[str, Any]]:
        if not self._stats:
            return None
        data = {
            "monitor": "module",
            "rank": FmkAdp.get_rank_id(),
            "rows": self._stats,
        }
        self._stats = []
        return data

    def _register_hooks(self, model: Any) -> None:
        module_config = self.config["module"]
        targets = set(module_config["targets"])
        for name, module in _iter_named_modules(model):
            if name in targets:
                self.register_hook(module, name)

    def register_hook(self, module: Any, module_name: str) -> None:  # pragma: no cover - to be implemented by subclasses
        raise NotImplementedError

    def _create_hook(self, module_name: str, hook_type: str):
        def hook(module, inputs, outputs):
            data: Dict[str, Any] = {"module_name": module_name, "hook_type": hook_type}
            if hook_type == "forward":
                self._process_tensors(outputs, "output", data)
            else:
                self._process_tensors(outputs, "grad_output", data)
            self._stats.append(data)

        return hook

    def _process_tensors(self, tensors: Any, prefix: str, data: Dict[str, Any]) -> None:
        if FmkAdp.is_tensor(tensors):
            data[prefix] = self._compute_stats(tensors)
        elif isinstance(tensors, (list, tuple)):
            for i, tensor in enumerate(tensors):
                if FmkAdp.is_tensor(tensor):
                    data[f"{prefix}_{i}"] = self._compute_stats(tensor)

    def _compute_stats(self, tensor: Any) -> Dict[str, float]:
        arr = FmkAdp.asnumpy(tensor).reshape(-1)
        stats: Dict[str, float] = {}
        for op in self.ops:
            try:
                if op == "min":
                    stats[op] = float(torch.min(tensor).cpu())
                elif op == "max":
                    stats[op] = float(torch.max(tensor).cpu())
                elif op == "mean":
                    stats[op] = float(torch.mean(tensor).cpu())
                elif op == "norm":
                    stats[op] = float(torch.linalg.norm(tensor).cpu())
                elif op == "nans":
                    stats[op] = float(torch.isnan(tensor).sum().cpu())
            except Exception:
                stats[op] = float("nan")
        return stats
