from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Set
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.common.file_utils import load_json
from msprobe.core.simon.base_monitor import BaseMonitor
from msprobe.core.simon.writer import CSVWriter
from msprobe.core.simon.framework_abstraction import create_monitor, resolve_framework, set_active_framework


class Simon:
    """
    Orchestrates data collection monitors based on a JSON configuration.
    """

    def __init__(self, config_path: str, framework: Optional[str] = None):
        self.config = self._load_config(config_path)
        self._validate_config()

        # 如果外部传入了 framework，则直接使用；否则从配置中解析
        self.framework = framework if framework is not None else resolve_framework(self.config)
        set_active_framework(self.framework)

        self.rank = FmkAdp.get_rank_id() # 这里用FmkAdp.get_rank_id()
        self.target_ranks = set(self.config.get("module_ranks", []))
        self.start_step = self.config.get("start_step", 0)
        self.stop_step = self.config.get("stop_step", float("inf"))
        self.step_interval = self.config.get("step_interval", 1)
        self.current_step = 0

        self.monitors = self._build_monitors()
        self._pending_rows: Dict[str, List[Dict[str, Any]]] = {}
        self.writer = CSVWriter(
            self.config.get("output_dir", "./"),
            rank=self.rank,
            async_write=bool(self.config.get("async_write", False)),
        )
        self._writer_closed = False

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        return load_json(config_path)

    def _validate_config(self):
        if not isinstance(self.config, dict):
            raise TypeError("Configuration must be a dictionary.")
        if "monitors" not in self.config:
            raise ValueError("Configuration must specify 'monitors'.")
        if not isinstance(self.config.get("monitors"), dict):
            raise ValueError("Configuration field 'monitors' must be a mapping of monitor name to config.")

    def _build_monitors(self) -> List[BaseMonitor]:
        monitor_configs = self.config.get("monitors", {})
        monitors: List[BaseMonitor] = []
        for monitor_type, monitor_config in monitor_configs.items():
            monitor = create_monitor(self.framework, monitor_type, monitor_config)
            if monitor is not None:
                setattr(monitor, "slug", monitor_type)
                monitors.append(monitor)
        return monitors

    def step_increment(self):
        """
        Increments the step and triggers collection and saving if necessary.
        """
        if self.target_ranks and self.rank not in self.target_ranks:
            return

        self.current_step += 1

        if self.should_collect():
            for monitor in self.monitors:
                data = monitor.collect()
                if not data:
                    continue
                slug = getattr(monitor, "slug", data.get("monitor", "monitor"))
                rows = data.get("rows", [])
                if rows:
                    self._pending_rows.setdefault(slug, []).extend(rows)
            self._flush_pending()

    def should_collect(self) -> bool:
        """
        Determines if data should be collected at the current step.
        """
        if not (self.start_step <= self.current_step < self.stop_step):
            return False
        if self.step_interval <= 1:
            return True
        # Collect every `step_interval` starting from start_step.
        return (self.current_step - self.start_step) % self.step_interval == 0

    def should_save(self) -> bool:
        """
        Determines if data should be saved at the current step.
        """
        # For now, we save at every collection step. This can be customized.
        return self.should_collect()

    def start(self, model=None, optimizer=None, **context):
        """
        Starts all registered monitors.
        """
        if self.target_ranks and self.rank not in self.target_ranks:
            return
        static_ctx = {
            "rank": self.rank,
            "output_dir": self.config.get("output_dir", "./"),
            "step_provider": lambda: self.current_step,
        }
        static_ctx.update(context)
        for monitor in self.monitors:
            monitor.start(model=model, optimizer=optimizer, **static_ctx)

    def stop(self):
        """
        Stops all registered monitors and saves any remaining data.
        """
        if self.target_ranks and self.rank not in self.target_ranks:
            return
        for monitor in self.monitors:
            monitor.stop()
        self._flush_pending(force=True)
        self._close_writer()

    def _flush_pending(self, force: bool = False) -> None:
        if not self._pending_rows:
            return
        for slug, rows in list(self._pending_rows.items()):
            if not rows:
                continue
            monitor_data = {
                "monitor": slug,
                "slug": slug,
                "rank": self.rank,
                "step": self.current_step,
                "rows": rows,
            }
            self.writer.write_monitor_data(monitor_data)
            if force:
                self._pending_rows[slug] = []

    def _close_writer(self) -> None:
        if self._writer_closed:
            return
        try:
            self.writer.close()
        finally:
            self._writer_closed = True
