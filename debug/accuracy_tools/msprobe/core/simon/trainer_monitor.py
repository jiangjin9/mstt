from __future__ import annotations

from typing import Any, Optional

from msprobe.core.simon.simon import Simon


class TrainerMonitor:
    """
    Thin facade for end users.

    Usage:
        monitor = TrainerMonitor("monitor_config.json", fr="pytorch")
        monitor.start(model=model, optimizer=optimizer)
        ...
        monitor.step()
        ...
        monitor.stop()
    """

    def __init__(self, config_path: str, fr: Optional[str] = None):
        self._simon = Simon(config_path, framework=fr)

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self._simon.start(model=model, optimizer=optimizer, **context)

    def step(self) -> None:
        self._simon.step_increment()

    def stop(self) -> None:
        self._simon.stop()
