from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Set

from msprobe.core.simon.base_monitor import BaseMonitor
from msprobe.core.simon.writer import CSVWriter
from msprobe.utils import abspath
from msprobe.utils.rank_utils import get_rank
from msprobe.core.simon.framework_abstraction import create_monitor, resolve_framework, set_active_framework

class Simon:
    """
    Orchestrates data collection monitors based on a JSON configuration.
    """

    def __init__(self, config_path: str):
        self.config = self._load_config(config_path)
        self._validate_config()

        self.framework = resolve_framework(self.config)
        set_active_framework(self.framework)

        self.rank = get_rank()
        self.target_ranks = set(self.config.get("target_ranks", []))
        self.start_step = self.config.get("start_step", 0)
        self.stop_step = self.config.get("stop_step", float("inf"))
        self.current_step = 0

        self.monitors = self._build_monitors()
        self.writer = CSVWriter(self.config.get("output_dir", "./"))

    def _load_config(self, config_path: str) -> Dict[str, Any]:
        with open(abspath(config_path), "r") as f:
            return json.load(f)

    def _validate_config(self):
        if not isinstance(self.config, dict):
            raise TypeError("Configuration must be a dictionary.")
        if "monitors" not in self.config:
            raise ValueError("Configuration must specify 'monitors'.")

    def _build_monitors(self) -> List[BaseMonitor]:
        monitor_configs = self.config.get("monitors", [])
        monitors = []
        for config in monitor_configs:
            if not config.get("enabled", True):
                continue
            monitor_type = config.get("type")
            if not monitor_type:
                raise ValueError("Monitor config must have a 'type'.")
            monitors.append(create_monitor(self.framework, monitor_type, config))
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
                if data:
                    self.writer.write_monitor_data(data)

        if self.should_save():
            # The CSVWriter writes data as it comes in, so we don't need an explicit save call here.
            # This can be adjusted if buffering is desired.
            pass

    def should_collect(self) -> bool:
        """
        Determines if data should be collected at the current step.
        """
        return self.start_step <= self.current_step < self.stop_step

    def should_save(self) -> bool:
        """
        Determines if data should be saved at the current step.
        """
        # For now, we save at every collection step. This can be customized.
        return self.should_collect()

    def start(self, model=None, optimizer=None):
        """
        Starts all registered monitors.
        """
        if self.target_ranks and self.rank not in self.target_ranks:
            return
        for monitor in self.monitors:
            monitor.start(model=model, optimizer=optimizer)

    def stop(self):
        """
        Stops all registered monitors and saves any remaining data.
        """
        if self.target_ranks and self.rank not in self.target_ranks:
            return
        for monitor in self.monitors:
            monitor.stop()
        self.writer.close()  # Changed from save() to close()