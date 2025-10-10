import json
import torch
import torch.nn as nn
from typing import Dict, List, Any, Optional
import warnings
from msprobe.core.simon.base_monitor import BaseMonitor

class ModuleMonitor(BaseMonitor):
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self._model: Optional[nn.Module] = None
        self._hooks: List[torch.utils.hooks.RemovableHandle] = []
        self._stats: List[Dict[str, Any]] = []

        self.stat_funcs = {
            "min": lambda x: x.min().item(),
            "max": lambda x: x.max().item(),
            "mean": lambda x: x.mean().item(),
            "norm": lambda x: x.norm().item(),
            "nans": lambda x: torch.isnan(x).sum().item()
        }
        self.ops = self.config.get("ops", list(self.stat_funcs.keys()))
        self.valid_ops = {op: self.stat_funcs[op] for op in self.ops if op in self.stat_funcs}
        self._validate_config()

    def _validate_config(self):
        if "module" not in self.config:
            raise ValueError("Config must contain 'module' section")
        module_config = self.config["module"]
        if "targets" not in module_config:
            raise ValueError("Module config must contain 'targets'")
        if not isinstance(module_config["targets"], list):
            raise ValueError("Targets must be a list")

    def start(self, model: nn.Module):
        if self._model is not None:
            warnings.warn("Monitor is already started.")
            return
        self._model = model
        self._register_hooks(model)

    def stop(self):
        if self._model is None:
            warnings.warn("Monitor is not started.")
            return
        for hook in self._hooks:
            hook.remove()
        self._hooks.clear()
        self._model = None

    def collect(self) -> Optional[Dict[str, Any]]:
        if not self._stats:
            return None
        data = {
            "monitor": "module",
            "rank": self.config.get("rank", 0),
            "rows": self._stats
        }
        self._stats = []
        return data

    def _register_hooks(self, model: nn.Module):
        module_config = self.config["module"]
        targets = set(module_config["targets"])
        for name, module in model.named_modules():
            if name in targets:
                self._hooks.append(module.register_forward_hook(self._create_hook(name, "forward")))
                self._hooks.append(module.register_full_backward_hook(self._create_hook(name, "backward")))

    def _create_hook(self, module_name: str, hook_type: str):
        def hook(module, inputs, outputs):
            data = {"module_name": module_name, "hook_type": hook_type}
            if hook_type == "forward":
                self._process_tensors(outputs, "output", data)
            else: # backward
                self._process_tensors(outputs, "grad_output", data)
            self._stats.append(data)
        return hook

    def _process_tensors(self, tensors: Any, prefix: str, data: Dict[str, Any]):
        if isinstance(tensors, torch.Tensor):
            data[prefix] = self._compute_stats(tensors)
        elif isinstance(tensors, (list, tuple)):
            for i, tensor in enumerate(tensors):
                if isinstance(tensor, torch.Tensor):
                    data[f"{prefix}_{i}"] = self._compute_stats(tensor)

    def _compute_stats(self, tensor: torch.Tensor) -> Dict[str, float]:
        stats = {}
        if not tensor.is_floating_point() and not tensor.is_complex():
            tensor = tensor.float()
        tensor_flat = tensor.detach().flatten()
        for op_name, op_func in self.valid_ops.items():
            try:
                stats[op_name] = op_func(tensor_flat)
            except Exception:
                stats[op_name] = float('nan')
        return stats
