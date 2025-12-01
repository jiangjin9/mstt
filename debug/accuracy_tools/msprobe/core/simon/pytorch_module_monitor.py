from typing import Any

import torch.nn as nn

from msprobe.core.simon.module_monitor import ModuleMonitor as _BaseModuleMonitor


class ModuleMonitor(_BaseModuleMonitor):
    """
    PyTorch 版 ModuleMonitor，实现具体 hook 注册。

    统计逻辑由基类完成：根据配置的 ops 对前向输出
    和反向 grad_output 做基础统计。
    """

    def register_hook(self, module: Any, module_name: str) -> None:
        if not isinstance(module, nn.Module):
            return
        fwd_hook = module.register_forward_hook(self._create_hook(module_name, "forward"))
        bwd_hook = module.register_full_backward_hook(self._create_hook(module_name, "backward"))
        self._hooks.extend([fwd_hook, bwd_hook])
