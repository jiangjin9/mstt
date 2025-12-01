from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Iterable, List, Tuple

from msprobe.core.simon.base_monitor import BaseMonitor


class GradHookMonitor(BaseMonitor, ABC):
    """
    Framework-agnostic base class for per-backward (micro-step) weight
    gradient monitoring.

    Responsibilities:
      - Build parameter name ↔ tensor mappings from a model.
      - Register per-parameter backward hooks to observe each backward's grad.
      - Compute statistics over each grad tensor and buffer rows for CSV.

    Subclasses only need to implement `iter_parameters`.
    """

    def __init__(self) -> None:
        super().__init__()
        self.param2name: Dict[Any, str] = {}
        self.name2param: Dict[str, Any] = {}
        self._param_hooks: Dict[Any, Any] = {}
        self._rows_buffer: List[Dict[str, Any]] = []
        # Whether to record every micro-step's grad. If False and
        # micro_batch_number > 1, only record when the micro-step counter
        # reaches that number (i.e., accumulated).
        self.monitor_mbs_grad: bool = False
        self.micro_batch_number: int = 1

    def set_config(self, config: Dict[str, Any]) -> None:
        """
        Extends BaseMonitor config with weight-grad specific options:
          - monitor_mbs_grad: bool
          - micro_batch_number: int
        """
        super().set_config(config)
        if not isinstance(config, dict):
            return
        self.monitor_mbs_grad = bool(config.get("monitor_mbs_grad", False))
        mbn = config.get("micro_batch_number", 1)
        try:
            self.micro_batch_number = int(mbn) if mbn is not None else 1
        except Exception:
            self.micro_batch_number = 1

    @abstractmethod
    def iter_parameters(self, model: Any) -> Iterable[Tuple[str, Any]]:
        """
        Yield (name, param) pairs for all parameters to be monitored.
        """

    def _build_param_maps(self, model: Any) -> None:
        self.param2name.clear()
        self.name2param.clear()
        for name, param in self.iter_parameters(model):
            if param is None:
                continue
            self.param2name[param] = name
            self.name2param[name] = param

    def start(self, model: Any = None, **context: Any) -> None:
        """
        Start monitoring by building parameter maps and registering
        per-parameter backward hooks.
        """
        self.set_context(**context)
        model = model or self._context.get("model")
        if model is None:
            raise ValueError("Model must be provided to start GradHookMonitor")

        self._build_param_maps(model)
        self._register_grad_hooks()

    def _register_grad_hooks(self) -> None:
        """
        Register backward hooks on all tracked parameters so that each
        micro-step's gradient can be monitored independently.
        """
        self._remove_grad_hooks()

        for param, name in self.param2name.items():
            if param is None or not hasattr(param, "register_hook"):
                continue

            def make_hook(p_name: str, p_param: Any):
                def _hook(grad):
                    if grad is None:
                        return

                    counter_name = "_wg_micro_step"
                    current = getattr(p_param, counter_name, 0) + 1
                    setattr(p_param, counter_name, current)

                    record = False
                    if self.monitor_mbs_grad:
                        record = True
                    else:
                        if self.micro_batch_number <= 1:
                            record = True
                        elif current >= self.micro_batch_number:
                            record = True

                    if record:
                        stats = self._compute_stats(grad)
                        self._rows_buffer.append({"name": p_name, **stats})

                    if self.micro_batch_number > 1 and current >= self.micro_batch_number:
                        setattr(p_param, counter_name, 0)

                return _hook

            handle = param.register_hook(make_hook(name, param))
            self._param_hooks[param] = handle

    def _remove_grad_hooks(self) -> None:
        for handle in self._param_hooks.values():
            try:
                handle.remove()
            except Exception:
                pass
        self._param_hooks.clear()

    def collect(self):
        if not self._rows_buffer:
            return None
        rows = self._rows_buffer
        self._rows_buffer = []

        slug = getattr(self, "slug", "weight_grad")
        step_provider = self._context.get("step_provider")
        step = step_provider() if callable(step_provider) else None
        rank = self._context.get("rank", None)

        return {
            "monitor": "weight_grad",
            "slug": slug,
            "rank": rank,
            "step": step,
            "rows": rows,
        }

    def stop(self) -> None:
        self._remove_grad_hooks()
        self.param2name.clear()
        self.name2param.clear()
        self._rows_buffer = []

