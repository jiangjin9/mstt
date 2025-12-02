from __future__ import annotations

from typing import Any, Dict, Optional

from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.common.file_utils import load_json
from msprobe.core.monitor_v2.base import BaseMonitorV2
from msprobe.core.monitor_v2.module import (
    PyTorchModuleMonitorV2,
    MindSporeModuleMonitorV2,
)
from msprobe.core.monitor_v2.writer import CSVWriterV2


_FRAMEWORK_ALIASES = {
    "pytorch": "pytorch",
    "pt": "pytorch",
    "torch": "pytorch",
    "mindspore": "mindspore",
    "ms": "mindspore",
}


def _resolve_framework(config: Dict[str, Any], fr: Optional[str]) -> str:
    candidate = fr or config.get("framework", "pytorch")
    key = str(candidate).strip().lower()
    if key not in _FRAMEWORK_ALIASES:
        raise ValueError(f"[monitor_v2] Unsupported framework '{candidate}'")
    return _FRAMEWORK_ALIASES[key]


class TrainerMonitorV2:
    """
    Thin orchestrator for monitor_v2.

    Usage (PyTorch):
        mon = TrainerMonitorV2("config.json", fr="pytorch")
        mon.start(model=model)
        for step in range(num_steps):
            ...
            mon.step()
        mon.stop()

    Config (minimal example):
        {
          "framework": "pytorch",
          "output_dir": "./simon_v2_out",
          "monitors": {
            "module": {
              "enabled": true,
              "targets": [],
              "ops": ["min", "max", "mean", "norm", "nans"]
            }
          }
        }
    """

    def __init__(self, config_path: str, fr: Optional[str] = None) -> None:
        self.config_path = config_path
        self.config: Dict[str, Any] = load_json(config_path)
        if not isinstance(self.config, dict):
            raise TypeError("[monitor_v2] Configuration must be a dictionary.")

        self.framework = _resolve_framework(self.config, fr)

        # Ensure framework adapter is initialised so that rank resolution and
        # tensor ops work correctly for the selected framework.
        try:
            FmkAdp.set_fmk(self.framework)
        except Exception:
            # Best-effort; fall back to default adapter behaviour.
            pass

        self.rank = FmkAdp.get_rank_id()
        self.current_step = 0
        self.output_dir = self.config.get("output_dir", "./")

        self.monitors = self._build_monitors()
        self.writer = CSVWriterV2(
            self.output_dir,
            rank=self.rank,
            async_write=bool(self.config.get("async_write", False)),
        )
        self._writer_closed = False

    def _build_monitors(self):
        monitors_cfg = self.config.get("monitors", {}) or {}
        monitors = []

        # module monitor (v2)
        module_cfg = monitors_cfg.get("module")
        if isinstance(module_cfg, dict) and module_cfg.get("enabled", True):
            cfg = {k: v for k, v in module_cfg.items() if k != "enabled"}
            if self.framework == "pytorch":
                mon: BaseMonitorV2 = PyTorchModuleMonitorV2()
            elif self.framework == "mindspore":
                mon = MindSporeModuleMonitorV2()
            else:
                raise ValueError(f"[monitor_v2] Module monitor not supported for framework '{self.framework}'")
            setattr(mon, "slug", "module")
            mon.set_config(cfg)
            monitors.append(mon)

        return monitors

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        """
        Start all configured monitors.
        """
        static_ctx = {
            "rank": self.rank,
            "output_dir": self.output_dir,
            "step_provider": lambda: self.current_step,
        }
        static_ctx.update(context)
        for mon in self.monitors:
            mon.start(model=model, **static_ctx)

    def step(self) -> None:
        """
        Increment step counter and collect/write data from monitors.
        """
        self.current_step += 1

        for mon in self.monitors:
            data = getattr(mon, "collect", None)
            if not callable(data):
                continue
            out = mon.collect()
            if not out:
                continue
            rows = out.get("rows") or []
            if not rows:
                continue
            # Reuse simon CSV writer structure.
            self.writer.write_monitor_data(out)

    def stop(self) -> None:
        """
        Stop all monitors and close writer.
        """
        for mon in self.monitors:
            mon.stop()
        self._close_writer()

    def _close_writer(self) -> None:
        if self._writer_closed:
            return
        try:
            self.writer.close()
        finally:
            self._writer_closed = True
