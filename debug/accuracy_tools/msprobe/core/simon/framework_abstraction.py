from __future__ import annotations

import inspect
from importlib import import_module
from typing import Any, Callable, Dict, Iterable, Optional, Union

from msprobe.core.common.const import Const
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.simon.base_monitor import BaseMonitor

# Type alias for monitor factories that accept a configuration dictionary.
MonitorFactory = Callable[[Dict[str, Any]], BaseMonitor]
MonitorTarget = Union[str, MonitorFactory, type]

# Registry for framework specific monitors.
_MONITOR_REGISTRY: Dict[str, Dict[str, MonitorTarget]] = {
    Const.PT_FRAMEWORK: {
        "module": "msprobe.core.simon.pytorch_module_monitor:ModuleMonitor",
        "optimizer": "msprobe.core.simon.pytorch_optimizer_monitor:PyTorchOptimizerMonitor",
        "weight_grad": "msprobe.core.simon.pytorch_weight_grad_monitor:PyTorchWeightGradMonitor",
    },
    Const.MS_FRAMEWORK: {
        "module": "msprobe.core.simon.mindspore_module_monitor:MindSporeModuleMonitor",
        "optimizer": "msprobe.core.simon.mindspore_optimizer_monitor:MindSporeOptimizerMonitor",
        "weight_grad": "msprobe.core.simon.mindspore_weight_grad_monitor:MindSporeWeightGradMonitor",
    },
}

# Registry for monitors that are framework agnostic.
_COMMON_MONITORS: Dict[str, MonitorTarget] = {}

# Framework alias mapping to normalised framework identifiers.
_FRAMEWORK_ALIASES: Dict[str, str] = {
    Const.PT_FRAMEWORK: Const.PT_FRAMEWORK,
    "pt": Const.PT_FRAMEWORK,
    "torch": Const.PT_FRAMEWORK,
    "pytorch": Const.PT_FRAMEWORK,
    Const.MS_FRAMEWORK: Const.MS_FRAMEWORK,
    "ms": Const.MS_FRAMEWORK,
    "mindspore": Const.MS_FRAMEWORK,
}


def _import_from_string(path: str) -> Any:
    if ":" in path:
        module_name, attr = path.split(":", 1)
    else:
        module_name, attr = path, None
    module = import_module(module_name)
    return getattr(module, attr) if attr else module


def _normalise_monitor_type(monitor_type: str) -> str:
    key = monitor_type.strip().lower()
    if key.endswith("_monitor"):
        key = key[: -len("_monitor")]
    return key


def _ensure_factory(target: MonitorTarget) -> MonitorFactory:
    if isinstance(target, str):
        resolved = _import_from_string(target)
    else:
        resolved = target

    if inspect.isclass(resolved) and issubclass(resolved, BaseMonitor):
        return resolved  # type: ignore[return-value]
    if callable(resolved):
        return resolved  # type: ignore[return-value]
    raise TypeError(f"Monitor target {target} is not callable")


def _get_registry(framework: Optional[str]) -> Dict[str, MonitorTarget]:
    return _COMMON_MONITORS if framework is None else _MONITOR_REGISTRY.setdefault(framework, {})


def resolve_framework(config: Optional[Dict[str, Any]]) -> str:
    candidate = (config or {}).get("framework", Const.PT_FRAMEWORK)
    key = str(candidate).strip().lower()
    if key not in _FRAMEWORK_ALIASES:
        raise ValueError(f"Unsupported framework '{candidate}'")
    return _FRAMEWORK_ALIASES[key]


def set_active_framework(framework: str) -> None:
    if framework not in FmkAdp.supported_fmk:
        raise ValueError(f"Framework '{framework}' not supported by adapter")
    FmkAdp.set_fmk(framework)


def get_rank(default: int = 0) -> int:
    return FmkAdp.get_rank_id() if FmkAdp.is_initialized() else default


def register_monitor(
    monitor_type: str,
    factory: MonitorTarget,
    framework: Optional[str] = None,
) -> None:
    key = _normalise_monitor_type(monitor_type)
    registry = _get_registry(framework)
    registry[key] = factory


def register_monitor_decorator(monitor_type: str, framework: Optional[str] = None):
    """
    Decorator form of register_monitor for user-defined monitors.
    """
    def decorator(cls_or_fn):
        register_monitor(monitor_type, cls_or_fn, framework=framework)
        return cls_or_fn
    return decorator


def list_monitors(framework: Optional[str] = None) -> Iterable[str]:
    names = set(_COMMON_MONITORS.keys())
    if framework is None:
        for registry in _MONITOR_REGISTRY.values():
            names.update(registry.keys())
    else:
        names.update(_MONITOR_REGISTRY.get(framework, {}).keys())
    return sorted(names)


def _prepare_monitor_config(monitor_type: str, config: Any) -> Optional[Dict[str, Any]]:
    if config is None:
        return None
    if not isinstance(config, dict):
        raise ValueError(f"Monitor '{monitor_type}' config must be a dictionary.")
    if not config.get("enabled", True):
        return None

    filtered = {k: v for k, v in config.items() if k != "enabled"}
    # If the user already grouped config by monitor_type, keep it.
    if monitor_type in filtered:
        return filtered

    # Optimizer-like monitors expect a flat dict instead of nested
    # under their monitor_type name so that common options such as
    # `params_have_main_grad` are available at top level.
    if monitor_type in ("optimizer", "weight_grad"):
        return filtered

    return {monitor_type: filtered}


def create_monitor(framework: str, monitor_type: str, config: Any) -> Optional[BaseMonitor]:
    prepared_config = _prepare_monitor_config(monitor_type, config)
    if prepared_config is None:
        return None

    key = _normalise_monitor_type(monitor_type)
    factory: Optional[MonitorTarget] = None
    if framework in _MONITOR_REGISTRY:
        factory = _MONITOR_REGISTRY[framework].get(key)
    if factory is None:
        factory = _COMMON_MONITORS.get(key)
    if factory is None:
        available = list_monitors(framework)
        raise ValueError(
            f"Monitor '{monitor_type}' is not registered for framework '{framework}'. "
            f"Available monitors: {available}"
        )
    monitor_cls = _ensure_factory(factory)
    monitor = monitor_cls()
    if hasattr(monitor, "set_config"):
        monitor.set_config(prepared_config)  # type: ignore[attr-defined]
    return monitor
