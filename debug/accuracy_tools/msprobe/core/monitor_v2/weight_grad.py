from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List

from msprobe.core.common.const import Const, MonitorConst
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.monitor_v2.base import BaseMonitorV2


class WeightGradMonitorV2(BaseMonitorV2, ABC):
    """
    Lightweight weight-gradient monitor that patches optimizer.step to grab
    pre/post gradients, reusing per-framework metric computation.
    """

    def __init__(self) -> None:
        super().__init__()
        self._optimizer: Any = None
        self._model: Any = None
        self._param2name: Dict[Any, str] = {}
        self._orig_step = None
        self._patched = False
        self._eps: float = 1e-8
        self._grad_hooks: List[Any] = []
        self.monitor_mbs_grad: bool = False
        self._micro_batch_number: int = 1
        self._param_micro_steps: Dict[Any, int] = {}

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        self._eps = float(config.get("eps", 1e-8))
        self.monitor_mbs_grad = bool(config.get("monitor_mbs_grad", False))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if self._optimizer is not None:
            return
        optimizer = optimizer or self._context.get("optimizer")
        if optimizer is None:
            raise ValueError("Optimizer must be provided to start WeightGradMonitorV2")
        self._optimizer = optimizer
        self._model = model or self._context.get("model")
        self._micro_batch_number = self._resolve_micro_batch_number()
        self._register_params(self._model, optimizer)
        self._patch_optimizer()

    def stop(self) -> None:
        if self._optimizer is None:
            return
        self._restore_optimizer()
        self._optimizer = None
        self._model = None
        self._rows = []
        self._param2name.clear()
        self._clear_grad_hooks()

    def _register_params(self, model: Any, optimizer: Any) -> None:
        if model is not None:
            for name, param in FmkAdp.named_parameters(model):
                self._param2name[param] = name
        if not self._param2name:
            # Fallback: enumerate optimizer params
            idx = 0
            for group in getattr(optimizer, "param_groups", []):
                for param in group.get("params", []):
                    self._param2name[param] = f"param_{idx}"
                    idx += 1
        self._register_pre_grad_hooks()

    def _register_pre_grad_hooks(self) -> None:
        self._param_micro_steps.clear()
        for param, name in self._param2name.items():
            # Skip parameters that are not trainable.
            if not getattr(param, "requires_grad", True):
                continue
            hook_fn = getattr(param, "register_hook", None)
            if callable(hook_fn):
                self._param_micro_steps[param] = 0
                handle = hook_fn(self._build_param_hook(name, param))
                self._grad_hooks.append(handle)

    def _build_param_hook(self, name: str, param: Any):
        def hook(grad):
            if grad is None:
                return
            current_idx = self._param_micro_steps.get(param, 0) + 1
            self._param_micro_steps[param] = current_idx
            should_record = True
            tag_name = name
            if self.monitor_mbs_grad:
                tag_name = f"{name}{MonitorConst.NAME_SEP}{current_idx}"
            else:
                if self._micro_batch_number > 0 and current_idx < self._micro_batch_number:
                    should_record = False
            if should_record:
                self._record_grad("pre_grad", tag_name, grad)
            if self._micro_batch_number > 0 and current_idx >= self._micro_batch_number:
                self._param_micro_steps[param] = 0
        return hook

    def _clear_grad_hooks(self) -> None:
        for h in self._grad_hooks:
            try:
                h.remove()
            except Exception:
                pass
        self._grad_hooks.clear()
        self._param_micro_steps.clear()

    def _patch_optimizer(self) -> None:
        if self._patched:
            return
        if not hasattr(self._optimizer, "step"):
            return
        self._orig_step = self._optimizer.step

        def patched_step(*args: Any, **kwargs: Any):
            self._capture_grads("post_grad")
            out = self._orig_step(*args, **kwargs)
            return out

        self._optimizer.step = patched_step  # type: ignore[assignment]
        self._patched = True

    def _restore_optimizer(self) -> None:
        if self._patched and self._orig_step is not None:
            self._optimizer.step = self._orig_step  # type: ignore[assignment]
        self._patched = False
        self._orig_step = None
        self._clear_grad_hooks()

    def _capture_grads(self, kind: str) -> None:
        tag2tensor: Dict[str, Any] = {}
        for param, name in self._param2name.items():
            grad = getattr(param, "grad", None)
            if grad is None or not FmkAdp.is_tensor(grad):
                continue
            tag2tensor[f"{name}.{kind}.0"] = grad
        self._record_grad_dict(kind, tag2tensor)

    def _resolve_micro_batch_number(self) -> int:
        candidates = [
            self.config.get("micro_batch_number"),
            self.config.get("grad_acc_steps"),
            self._context.get("micro_batch_number"),
            self._context.get("grad_acc_steps"),
        ]
        for candidate in candidates:
            if candidate is None:
                continue
            try:
                value = int(candidate)
            except (TypeError, ValueError):
                continue
            if value > 0:
                return value
        return 1

    def _record_grad(self, kind: str, name: str, grad: Any) -> None:
        if grad is None or not FmkAdp.is_tensor(grad):
            return
        self._record_grad_dict(kind, {f"{name}.{kind}.0": grad})

    def _record_grad_dict(self, kind: str, tag2tensor: Dict[str, Any]) -> None:
        if not tag2tensor:
            return
        stats = self._compute_metrics(tag2tensor)
        for tag, op_dict in stats.items():
            row = {
                "module_name": tag,
                # use kind to distinguish pre_grad / post_grad
                "hook_type": kind,
                "stats": {op: self._detach_stat(val) for op, val in op_dict.items()},
            }
            self._rows.append(row)

    def _detach_stat(self, value: Any) -> Any:
        if value is None or not FmkAdp.is_tensor(value):
            return value
        if FmkAdp.fmk == Const.PT_FRAMEWORK:
            return value.detach()
        try:
            value.stop_gradient = True  # type: ignore[attr-defined]
        except AttributeError:
            pass
        return value

    @abstractmethod
    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        ...


class PyTorchWeightGradMonitorV2(WeightGradMonitorV2):
    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.pytorch.monitor.module_metric import get_metrics

        return get_metrics(self._ops, tag2tensor, self._eps, {})


class MindSporeWeightGradMonitorV2(WeightGradMonitorV2):
    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.mindspore.monitor.utils import get_metrics

        return get_metrics(self._ops, tag2tensor, self._eps, {})
