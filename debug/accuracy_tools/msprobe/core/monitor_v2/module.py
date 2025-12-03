from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Tuple

from msprobe.core.common.const import Const
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.monitor_v2.base import BaseMonitorV2


def _iter_named_modules(model: Any):
    if model is None:
        return ()
    return FmkAdp.iter_named_modules(model)


class ModuleMonitorV2(BaseMonitorV2, ABC):
    def __init__(self) -> None:
        super().__init__()
        self._model: Optional[Any] = None
        self._hooks: List[Any] = []
        self._rows: List[Dict[str, Any]] = []
        self._targets: List[str] = []
        self._eps: float = 1e-8

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        self._targets = config.get("targets", [])
        self._eps = float(config.get("eps", 1e-8))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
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
        self._add_hook(self._try_register_hook(
            module.register_forward_pre_hook,
            self._build_forward_pre_hook(module_name),
        ))
        self._add_hook(self._try_register_hook(
            module.register_forward_hook,
            self._build_forward_hook(module_name),
        ))
        backward_handle = self._register_backward_hook(module, module_name)
        self._add_hook(backward_handle)

    @abstractmethod
    def _register_backward_hook(self, module: Any, module_name: str) -> Any:
        ...

    def _build_forward_pre_hook(self, module_name: str):
        def hook(module: Any, inputs: Any, kwargs: Optional[Dict[str, Any]] = None):
            tag2tensor, idx = self._collect_tagged_tensors(module_name, "input", inputs)
            if kwargs:
                extras, _ = self._collect_tagged_tensors(module_name, "input", tuple(kwargs.values()), idx)
                tag2tensor.update(extras)
            self._record_hook_data(module_name, "input", tag2tensor, "forward")
        return hook

    def _build_forward_hook(self, module_name: str):
        def hook(module: Any, inputs: Any, outputs: Any, kwargs: Optional[Dict[str, Any]] = None):
            tag2tensor, _ = self._collect_tagged_tensors(module_name, "output", outputs)
            self._record_hook_data(module_name, "output", tag2tensor, "forward")
        return hook

    def _build_backward_hook(self, module_name: str):
        def hook(module: Any, grad_inputs: Any, grad_outputs: Any):
            input_tags, _ = self._collect_tagged_tensors(module_name, "grad_input", grad_inputs)
            output_tags, _ = self._collect_tagged_tensors(module_name, "grad_output", grad_outputs)
            self._record_hook_data(module_name, "grad_input", input_tags, "backward")
            self._record_hook_data(module_name, "grad_output", output_tags, "backward")
        return hook

    def _record_hook_data(self, module_name: str, io_kind: str, tag2tensor: Dict[str, Any], hook_type: str) -> None:
        if not tag2tensor:
            return
        stats = self._compute_metrics(tag2tensor)
        if not stats:
            return
        for tag, op_dict in stats.items():
            row = {
                "module_name": tag,
                "hook_type": hook_type,
                "io_kind": io_kind,
                "stats": {op: self._detach_stat(value) for op, value in op_dict.items()},
            }
            self._rows.append(row)

    def _collect_tagged_tensors(
        self,
        module_name: str,
        io_kind: str,
        tensors: Any,
        start_idx: int = 0,
    ) -> Tuple[Dict[str, Any], int]:
        tagged: Dict[str, Any] = {}
        idx = start_idx
        if tensors is None:
            return tagged, idx
        if FmkAdp.is_tensor(tensors):
            tagged[f"{module_name}.{io_kind}.{idx}"] = tensors
            return tagged, idx + 1
        if isinstance(tensors, (list, tuple)):
            for tensor in tensors:
                if not FmkAdp.is_tensor(tensor):
                    continue
                tagged[f"{module_name}.{io_kind}.{idx}"] = tensor
                idx += 1
        return tagged, idx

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

    @staticmethod
    def _try_register_hook(register_fn: Any, hook: Any) -> Any:
        if register_fn is None:
            return None
        try:
            return register_fn(hook, with_kwargs=True)
        except TypeError:
            return register_fn(hook)

    def _add_hook(self, handle: Any) -> None:
        if handle is not None:
            self._hooks.append(handle)

    @abstractmethod
    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        ...


class PyTorchModuleMonitorV2(ModuleMonitorV2):
    def _register_backward_hook(self, module: Any, module_name: str) -> Any:
        return module.register_full_backward_hook(self._build_backward_hook(module_name))

    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.pytorch.monitor.module_metric import get_metrics

        return get_metrics(self._ops, tag2tensor, self._eps, {})


class MindSporeModuleMonitorV2(ModuleMonitorV2):
    def _register_backward_hook(self, module: Any, module_name: str) -> Any:
        return module.register_backward_hook(self._build_backward_hook(module_name))

    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.mindspore.monitor.utils import get_metrics

        return get_metrics(self._ops, tag2tensor, self._eps, {})


class WeightGradMonitorV2(BaseMonitorV2, ABC):
    """
    Lightweight weight-gradient monitor that patches optimizer.step to grab
    pre/post gradients, reusing per-framework metric computation.
    """

    def __init__(self) -> None:
        super().__init__()
        self._optimizer: Any = None
        self._model: Any = None
        self._hooks: List[Any] = []
        self._rows: List[Dict[str, Any]] = []
        self._param2name: Dict[Any, str] = {}
        self._orig_step = None
        self._patched = False
        self._eps: float = 1e-8
        self._grad_hooks: List[Any] = []

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        self._eps = float(config.get("eps", 1e-8))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if self._optimizer is not None:
            return
        optimizer = optimizer or self._context.get("optimizer")
        if optimizer is None:
            raise ValueError("Optimizer must be provided to start WeightGradMonitorV2")
        self._optimizer = optimizer
        self._model = model or self._context.get("model")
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

    def collect(self) -> Optional[Dict[str, Any]]:
        if not self._rows:
            return None
        step_provider = self._context.get("step_provider")
        step = step_provider() if callable(step_provider) else None
        rank = self._context.get("rank", FmkAdp.get_rank_id())
        data = {
            "monitor": "weight_grad",
            "slug": getattr(self, "slug", "weight_grad"),
            "rank": rank,
            "step": step,
            "rows": self._rows,
        }
        self._rows = []
        return data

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
        for param, name in self._param2name.items():
            hook_fn = getattr(param, "register_hook", None)
            if callable(hook_fn):
                handle = hook_fn(lambda g, n=name: self._record_grad("pre_grad", n, g))
                self._grad_hooks.append(handle)

    def _clear_grad_hooks(self) -> None:
        for h in self._grad_hooks:
            try:
                h.remove()
            except Exception:
                pass
        self._grad_hooks.clear()

    def _patch_optimizer(self) -> None:
        if self._patched:
            return
        if not hasattr(self._optimizer, "step"):
            return
        self._orig_step = self._optimizer.step

        def patched_step(*args: Any, **kwargs: Any):
            self._capture_grads("pre_grad")
            out = self._orig_step(*args, **kwargs)
            self._capture_grads("post_grad")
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
                "hook_type": "optimizer",
                "io_kind": kind,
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
