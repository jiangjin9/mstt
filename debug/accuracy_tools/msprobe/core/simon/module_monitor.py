from typing import Any, Dict, Iterable, List, Optional, Tuple

from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.simon.base_monitor import BaseMonitor


def _iter_named_modules(model: Any) -> Iterable[Tuple[str, Any]]:
    """
    Lightweight named_modules abstraction that works for both torch and mindspore models.
    """
    if hasattr(model, "named_modules"):
        yield from model.named_modules()
    elif hasattr(model, "cells_and_names"):
        yield from model.cells_and_names()
    else:
        return


class ModuleMonitor(BaseMonitor):
    """
    Framework-agnostic module monitor。

    子类只需实现 `register_hook`，负责把这里创建的 hook
    挂到具体框架的模块对象上即可。
    """

    def __init__(self):
        super().__init__()
        self._model: Optional[Any] = None
        self._hooks: List[Any] = []
        self._stats: List[Dict[str, Any]] = []
        self.ops: List[str] = []

    def set_config(self, config: Dict[str, Any]) -> None:
        """
        接收形如：
        {
          "module": {"targets": [...], "ops": [...]},
          "interval": ...,
          ...
        }
        的配置，内部只关注 module 子段和 ops。
        """
        if not isinstance(config, dict):
            raise TypeError("ModuleMonitor config must be a dictionary.")
        self.config = config
        self._validate_config()
        module_cfg = self.config.get("module", {})
        self.ops = module_cfg.get("ops", ["min", "max", "mean", "norm", "nans"])
        # 使用 BaseMonitor 的统计算子配置
        self._configure_ops(self.ops)

    def _validate_config(self) -> None:
        if "module" not in self.config:
            raise ValueError("Config must contain 'module' section")
        module_config = self.config["module"]
        if "targets" not in module_config:
            raise ValueError("Module config must contain 'targets'")
        if not isinstance(module_config["targets"], list):
            raise ValueError("Targets must be a list")

    def start(self, model: Any = None, **context: Any) -> None:
        """
        保存上下文并在目标模块上注册 hook。
        """
        self.set_context(**context)
        if self._model is not None:
            return
        model = model or self._context.get("model")
        if model is None:
            raise ValueError("Model must be provided to start ModuleMonitor")
        self._model = model
        self._register_hooks(model)

    def stop(self) -> None:
        """
        取消所有 hook 并重置状态。
        """
        if self._model is None:
            return
        for hook in self._hooks:
            try:
                hook.remove()
            except Exception:
                # 某些框架的 hook 可能不支持 remove，这里静默忽略。
                pass
        self._hooks.clear()
        self._model = None

    def collect(self) -> Optional[Dict[str, Any]]:
        """
        返回一次采集结果，并清空内部缓冲。
        """
        if not self._stats:
            return None
        step_provider = self._context.get("step_provider")
        step = step_provider() if callable(step_provider) else None
        rank = self._context.get("rank", FmkAdp.get_rank_id())
        data = {
            "monitor": "module",
            "rank": rank,
            "step": step,
            "rows": self._stats,
        }
        self._stats = []
        return data

    def _register_hooks(self, model: Any) -> None:
        module_config = self.config["module"]
        targets = module_config["targets"]  # 关键字列表，用于模块名匹配；空列表表示全量模块
        for name, module in _iter_named_modules(model):
            # targets 为空时表示匹配所有模块；否则做关键词匹配
            if not targets or any(keyword in name for keyword in targets):
                self.register_hook(module, name)

    def register_hook(self, module: Any, module_name: str) -> None:  # pragma: no cover - to be implemented by subclasses
        """
        由具体框架实现，将 _create_hook 生成的 hook 注册到模块上。
        """
        raise NotImplementedError

    def _create_hook(self, module_name: str, hook_type: str):
        """
        返回前/后向 hook 函数。
        """

        def hook(module, inputs, outputs):
            io_kind = "output" if hook_type == "forward" else "grad_output"
            self._process_tensors(module_name, io_kind, outputs, hook_type)

        return hook

    def _process_tensors(self, module_name: str, io_kind: str, tensors: Any, hook_type: str) -> None:
        """
        将张量或张量列表展开成多行，每行：
        {
          "module_name": "<module>.<input|output>.<index>",
          "hook_type": "forward"/"backward",
          "min": ...,
          "max": ...,
          "mean": ...,
          "norm": ...,
          "nans": ...,
          ...
        }
        """
        # 单个张量
        if FmkAdp.is_tensor(tensors):
            stats = self._compute_stats(tensors)
            row: Dict[str, Any] = {
                "module_name": f"{module_name}.{io_kind}.0",
                "hook_type": hook_type,
            }
            row.update(stats)
            self._stats.append(row)
            return

        # 张量列表/元组
        if isinstance(tensors, (list, tuple)):
            for i, tensor in enumerate(tensors):
                if not FmkAdp.is_tensor(tensor):
                    continue
                stats = self._compute_stats(tensor)
                row: Dict[str, Any] = {
                    "module_name": f"{module_name}.{io_kind}.{i}",
                    "hook_type": hook_type,
                }
                row.update(stats)
                self._stats.append(row)

