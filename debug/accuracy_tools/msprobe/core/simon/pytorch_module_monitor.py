import torch.nn as nn
from typing import Any

from msprobe.core.simon.module_monitor import ModuleMonitor as _BaseModuleMonitor


class ModuleMonitor(_BaseModuleMonitor):
    """
    PyTorch implementation of ModuleMonitor. All shared behaviour lives in the
    base class; only the hook wiring is framework specific.
    """

    def register_hook(self, module: Any, module_name: str) -> None:
        if not isinstance(module, nn.Module):
            return
        forward_hook = module.register_forward_hook(self._create_hook(module_name, "forward"))
        backward_hook = module.register_full_backward_hook(self._create_hook(module_name, "backward"))
        self._hooks.extend([forward_hook, backward_hook])
