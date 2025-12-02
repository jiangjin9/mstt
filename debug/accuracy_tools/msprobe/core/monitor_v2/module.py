from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from msprobe.core.common.const import Const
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
        self._op_funcs: Dict[str, Callable[[Any], Any]] = {}
        self._op_order: List[str] = []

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

    def _configure_ops(self, ops: Optional[Iterable[str]] = None) -> None:
        default_ops = self._get_default_ops()
        requested = list(ops) if isinstance(ops, Iterable) else list(default_ops.keys())
        filtered: Dict[str, Callable[[Any], Any]] = {}
        for name in requested:
            if name in default_ops:
                filtered[name] = default_ops[name]
        if not filtered:
            filtered = dict(default_ops)
        self._op_funcs = filtered
        self._op_order = list(filtered.keys())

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

    def _register_module_hooks(self, module: Any, module_name: str) -> None:
        if not FmkAdp.is_nn_module(module):
            return

        input_hook = self._create_input_hook(module_name)
        input_wrapper = self._wrap_input_hook(input_hook)
        input_handle = self._try_register_hook(module.register_forward_pre_hook, input_wrapper)
        self._add_hook(input_handle)

        output_hook = self._create_output_hook(module_name)
        output_wrapper = self._wrap_output_hook(output_hook)
        output_handle = self._try_register_hook(module.register_forward_hook, output_wrapper)
        self._add_hook(output_handle)

    def _create_input_hook(self, module_name: str):
        def hook(inputs: Any, kwargs: Optional[Any] = None):
            tensors = self._merge_hook_inputs(inputs, kwargs)
            self._process_tensors(module_name, "input", tensors, "forward")

        return hook

    def _create_output_hook(self, module_name: str):
        def hook(outputs: Any):
            self._process_tensors(module_name, "output", outputs, "forward")

        return hook

    def _wrap_input_hook(self, hook_fn: Callable[[Any, Optional[Any]], None]):
        def wrapper(*hook_args: Any):
            inputs = hook_args[1] if len(hook_args) > 1 else ()
            kwargs = hook_args[2] if len(hook_args) > 2 else None
            hook_fn(inputs, kwargs)

        return wrapper

    def _wrap_output_hook(self, hook_fn: Callable[[Any], None]):
        def wrapper(*hook_args: Any):
            outputs = None
            if FmkAdp.fmk == Const.PT_FRAMEWORK:
                outputs = hook_args[2] if len(hook_args) > 2 else None
            else:
                if len(hook_args) > 3:
                    outputs = hook_args[3]
                elif len(hook_args) > 2:
                    outputs = hook_args[2]
            hook_fn(outputs)

        return wrapper

    @staticmethod
    def _try_register_hook(register_fn: Callable[..., Any], wrapper: Callable[..., Any]):
        try:
            return register_fn(wrapper, with_kwargs=True)
        except TypeError:
            return register_fn(wrapper)

    def _add_hook(self, handle: Any) -> None:
        if handle is not None:
            self._hooks.append(handle)

    @staticmethod
    def _merge_hook_inputs(inputs: Any, kwargs: Optional[Dict[str, Any]]) -> Tuple[Any, ...]:
        merged: List[Any] = []
        if isinstance(inputs, (list, tuple)):
            merged.extend(inputs)
        elif inputs is not None:
            merged.append(inputs)
        if kwargs:
            merged.extend(kwargs.values())
        return tuple(merged)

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
                "io_kind": io_kind,
                "stats": stats,
            }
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
                    "io_kind": io_kind,
                    "stats": stats,
                }
                self._rows.append(row)

    def _compute_stats(self, tensor: Any) -> Dict[str, Any]:
        stats: Dict[str, Any] = {}
        for op_name in self._op_order:
            op_func = self._op_funcs[op_name]
            try:
                stats[op_name] = op_func(tensor)
            except Exception:
                stats[op_name] = self._nan_tensor_like(tensor)
        return stats

    def _nan_tensor_like(self, tensor: Any) -> Any:
        if FmkAdp.fmk == Const.PT_FRAMEWORK:
            import torch

            dtype = getattr(tensor, "dtype", None)
            if getattr(dtype, "is_floating_point", False):
                target_dtype = dtype
            else:
                target_dtype = torch.float32
            device = getattr(tensor, "device", torch.device("cpu"))
            return torch.full((), float("nan"), dtype=target_dtype, device=device)

        from mindspore import Tensor, dtype as mstype

        return Tensor(float("nan"), dtype=mstype.float32)

    @abstractmethod
    def _get_default_ops(self) -> Dict[str, Callable[[Any], Any]]:
        ...


class PyTorchModuleMonitorV2(ModuleMonitorV2):
    """
    PyTorch implementation of ModuleMonitorV2.
    """

    def _get_default_ops(self) -> Dict[str, Callable[[Any], Any]]:
        import torch

        def ensure_float(x: Any) -> Any:
            if getattr(x, "dtype", None) and getattr(x.dtype, "is_floating_point", False):
                return x
            return x.float()

        return {
            "min": lambda t: ensure_float(t).min(),
            "max": lambda t: ensure_float(t).max(),
            "mean": lambda t: ensure_float(t).mean(),
            "norm": lambda t: ensure_float(t).norm(),
            "nans": lambda t: torch.isnan(ensure_float(t)).sum(),
        }


class MindSporeModuleMonitorV2(ModuleMonitorV2):
    """
    MindSpore implementation of ModuleMonitorV2.
    """

    def _get_default_ops(self) -> Dict[str, Callable[[Any], Any]]:
        from mindspore import mint, ops, dtype as mstype

        def to_float(x: Any) -> Any:
            return x.astype(mstype.float32)

        norm_fn = mint.norm if hasattr(mint, "norm") else ops.norm

        return {
            "min": lambda t: mint.min(t),
            "max": lambda t: mint.max(t),
            "mean": lambda t: mint.mean(to_float(t)),
            "norm": lambda t: norm_fn(to_float(t)),
            "nans": lambda t: ops.isnan(to_float(t)).sum(),
        }
