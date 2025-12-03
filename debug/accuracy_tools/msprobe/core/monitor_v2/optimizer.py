from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from msprobe.core.common.const import Const
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.monitor_v2.base import BaseMonitorV2


class OptimizerMVMonitorV2(BaseMonitorV2, ABC):
    """
    Optimizer monitor for mv_distribution (Adam-style first/second moments).

    This class reuses the framework-specific OptimizerMon backends from
    `mindspore/monitor` and `pytorch/monitor`, but exposes a minimal,
    monitor_v2-style interface:

      - start(model, optimizer, **ctx): remember optimizer, build backend, map params.
      - collect(): fetch m/v for each parameter, compute statistics, and emit rows.

    No optimizer.step patching is performed here; we rely on the training
    loop calling `TrainerMonitorV2.step()` *after* optimizer.step so that
    the optimizer states already reflect the latest update.
    """

    def __init__(self) -> None:
        super().__init__()
        self._optimizer: Any = None
        self._backend: Any = None
        self._param2name: Dict[Any, str] = {}
        self._eps: float = 1e-8

        # Flags consumed by legacy optimizer_collect backends.
        self.mv_distribution: bool = True
        self.mg_direction: bool = False
        self.ur_distribution: bool = False

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        self._eps = float(config.get("eps", 1e-8))
        # Allow mv_distribution to be toggled, defaulting to True for this monitor.
        self.mv_distribution = bool(config.get("mv_distribution", True))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if self._optimizer is not None:
            return
        optimizer = optimizer or self._context.get("optimizer")
        if optimizer is None:
            raise ValueError("Optimizer must be provided to start OptimizerMVMonitorV2")
        self._optimizer = optimizer
        model = model or self._context.get("model")
        self._register_params(model, optimizer)
        self._backend = self._build_backend(optimizer)

    def stop(self) -> None:
        self._optimizer = None
        self._backend = None
        self._param2name.clear()
        self._rows = []

    def collect(self) -> Dict[str, Any] | None:
        """
        Fetch m/v from backend and convert into per-parameter rows with stats.
        """
        if not self.mv_distribution or self._backend is None or not self._param2name:
            return None
        exp_avg_dict, exp_avg_sq_dict = self._fetch_mv_dicts()
        self._rows = []
        self._record_mv("exp_avg", exp_avg_dict)
        self._record_mv("exp_avg_sq", exp_avg_sq_dict)
        return super().collect()

    def _register_params(self, model: Any, optimizer: Any) -> None:
        self._param2name.clear()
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

    def _record_mv(self, metric_type: str, name2tensor: Dict[str, Any]) -> None:
        if not name2tensor:
            return
        tag2tensor: Dict[str, Any] = {}
        for name, tensor in name2tensor.items():
            if tensor is None or not FmkAdp.is_tensor(tensor):
                continue
            tag2tensor[f"{name}.{metric_type}"] = tensor
        if not tag2tensor:
            return
        stats = self._compute_metrics(tag2tensor)
        if not stats:
            return
        for tag, op_dict in stats.items():
            row = {
                "module_name": tag,
                "hook_type": metric_type,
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
    def _build_backend(self, optimizer: Any) -> Any:
        """
        Return a framework-specific OptimizerMon implementation.
        """

    @abstractmethod
    def _fetch_mv_dicts(self) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """
        Return (exp_avg_dict, exp_avg_sq_dict) from the backend.
        """

    @abstractmethod
    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """
        Compute statistics over the given tensors.
        """


class PyTorchOptimizerMVMonitorV2(OptimizerMVMonitorV2):
    def _build_backend(self, optimizer: Any) -> Any:
        from msprobe.pytorch.monitor.optimizer_collect import OptimizerMonFactory

        return OptimizerMonFactory.create_optimizer_mon(optimizer)

    def _fetch_mv_dicts(self) -> tuple[Dict[str, Any], Dict[str, Any]]:
        from msprobe.core.monitor.utils import MVResult

        result = self._backend.fetch_mv(self, self._param2name)
        if isinstance(result, MVResult):
            return result.exp_avg, result.exp_avg_sq
        # Fallback: assume a tuple-like (exp_avg, exp_avg_sq, update, ratio)
        try:
            exp_avg_dict, exp_avg_sq_dict = result[0], result[1]
            return exp_avg_dict, exp_avg_sq_dict
        except Exception:
            return {}, {}

    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.pytorch.monitor.module_metric import get_metrics

        return get_metrics(self._ops, tag2tensor, self._eps, {})


class MindSporeOptimizerMVMonitorV2(OptimizerMVMonitorV2):
    def _build_backend(self, optimizer: Any) -> Any:
        from msprobe.mindspore.monitor.optimizer_collect import OptimizerMonFactory

        return OptimizerMonFactory.create_optimizer_mon(optimizer)

    def _fetch_mv_dicts(self) -> tuple[Dict[str, Any], Dict[str, Any]]:
        result = self._backend.fetch_mv(self, self._param2name)
        # MindSpore optimizer_collect currently returns 4 plain dicts.
        try:
            exp_avg_dict, exp_avg_sq_dict = result[0], result[1]
            return exp_avg_dict, exp_avg_sq_dict
        except Exception:
            return {}, {}

    def _compute_metrics(self, tag2tensor: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        from msprobe.mindspore.monitor.utils import get_metrics

        return get_metrics(self._ops, tag2tensor, self._eps, {})

