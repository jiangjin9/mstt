from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Iterable, List, Optional, Tuple

from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.monitor_v2.base import BaseMonitorV2


def _iter_named_modules(model: Any) -> Iterable[Tuple[str, Any]]:
    """
    Lightweight named_modules abstraction that delegates to the framework
    adapter so that framework-specific details stay in a single place.
    """
    if model is None:
        return
    for name, module in FmkAdp.iter_named_modules(model):
        yield name, module


class ModuleMonitorV2(BaseMonitorV2, ABC):
    """
    Framework-agnostic module monitor (v2).

    Responsibilities:
      - Parse a minimal module config:
          {
            "targets": [...],        # empty list = all modules
            "ops": ["min", "max", ...]
          }
      - Traverse modules and register forward/backward hooks.
      - Produce rows in the unified format:
          {
            "module_name": "<module>.(output|grad_output).<index>",
            "hook_type": "forward"/"backward",
            "min": ...,
            "max": ...,
            "mean": ...,
            "norm": ...,
            "nans": ...,
            ...
          }
    """

    def __init__(self) -> None:
        super().__init__()
        self._model: Optional[Any] = None
        self._hooks: List[Any] = []
        self._rows: List[Dict[str, Any]] = []
        self._targets: List[str] = []

    def set_config(self, config: Dict[str, Any]) -> None:
        """
        Expected config (per-monitor, already filtered by framework layer):
            {
              "targets": [...],          # list of substrings, [] = all modules
              "ops": ["min", "max", ...]
            }
        """
        if not isinstance(config, dict):
            raise TypeError("ModuleMonitorV2 config must be a dictionary.")
        self.config = config
        self._validate_config()
        self._targets = config.get("targets", [])
        self._configure_ops(config.get("ops"))

    def _validate_config(self) -> None:
        targets = self.config.get("targets", [])
        if not isinstance(targets, list):
            raise ValueError("ModuleMonitorV2 'targets' must be a list.")

    def start(self, model: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if self._model is not None:
            return
        model = model or self._context.get("model")
        if model is None:
            raise ValueError("Model must be provided to start ModuleMonitorV2")
        self._model = model
        self._register_hooks(model)

    def stop(self) -> None:
        if self._model is None:
            return
        for hook in self._hooks:
            try:
                hook.remove()
            except Exception:
                pass
        self._hooks.clear()
        self._model = None

    def collect(self) -> Optional[Dict[str, Any]]:
        if not self._rows:
            return None
        step_provider = self._context.get("step_provider")
        step = step_provider() if callable(step_provider) else None
        rank = self._context.get("rank", FmkAdp.get_rank_id())
        data = {
            "monitor": "module",
            "slug": getattr(self, "slug", "module"),
            "rank": rank,
            "step": step,
            "rows": self._rows,
        }
        self._rows = []
        return data

    def _register_hooks(self, model: Any) -> None:
        targets = self._targets
        for name, module in _iter_named_modules(model):
            if not targets or any(keyword in name for keyword in targets):
                self._register_module_hooks(module, name)

    @abstractmethod
    def _register_module_hooks(self, module: Any, module_name: str) -> None:
        """
        Framework-specific hook registration. Implementations should create
        forward/backward hooks using `_create_hook` and append the hook
        handles to `self._hooks`.
        """

    def _create_hook(self, module_name: str, hook_type: str):
        """
        Unified forward/backward hook that records both inputs and outputs:
          - forward:  input / output
          - backward: grad_input / grad_output
        """

        def hook(module, inputs, outputs):
            if hook_type == "forward":
                # forward inputs / outputs
                self._process_tensors(module_name, "input", inputs, hook_type)
                self._process_tensors(module_name, "output", outputs, hook_type)
            else:
                # backward: inputs = grad_input, outputs = grad_output
                self._process_tensors(module_name, "grad_input", inputs, hook_type)
                self._process_tensors(module_name, "grad_output", outputs, hook_type)

        return hook

    def _process_tensors(self, module_name: str, io_kind: str, tensors: Any, hook_type: str) -> None:
        """
        Expand tensors into rows with unified naming:
          module_name.<io_kind>.<index>
        """
        if FmkAdp.is_tensor(tensors):
            stats = self._compute_stats(tensors)
            row: Dict[str, Any] = {
                "module_name": f"{module_name}.{io_kind}.0",
                "hook_type": hook_type,
            }
            row.update(stats)
            self._rows.append(row)
            return

        if isinstance(tensors, (list, tuple)):
            for i, tensor in enumerate(tensors):
                if not FmkAdp.is_tensor(tensor):
                    continue
                stats = self._compute_stats(tensor)
                row = {
                    "module_name": f"{module_name}.{io_kind}.{i}",
                    "hook_type": hook_type,
                }
                row.update(stats)
                self._rows.append(row)


class PyTorchModuleMonitorV2(ModuleMonitorV2):
    """
    PyTorch implementation of ModuleMonitorV2.
    """

    def _register_module_hooks(self, module: Any, module_name: str) -> None:
        # Use framework adapter type checks to avoid hard dependency at
        # import time and to stay aligned with the active framework.
        if not FmkAdp.is_nn_module(module):
            return

        fwd_hook = module.register_forward_hook(self._create_hook(module_name, "forward"))
        bwd_hook = module.register_full_backward_hook(self._create_hook(module_name, "backward"))
        self._hooks.extend([fwd_hook, bwd_hook])


class MindSporeModuleMonitorV2(ModuleMonitorV2):
    """
    MindSpore implementation of ModuleMonitorV2.
    """

    def _register_module_hooks(self, module: Any, module_name: str) -> None:
        if not FmkAdp.is_nn_module(module):
            return

        fwd_hook_fn = self._create_hook(module_name, "forward")
        bwd_hook_fn = self._create_hook(module_name, "backward")

        def fwd_wrapper(cell, inputs, outputs):
            return fwd_hook_fn(cell, inputs, outputs)

        def bwd_wrapper(cell, grad_inputs, grad_outputs):
            return bwd_hook_fn(cell, grad_inputs, grad_outputs)

        self._hooks.append(module.register_forward_hook(fwd_wrapper))
        self._hooks.append(module.register_backward_hook(bwd_wrapper))
