from typing import Any

from mindspore import nn

from msprobe.core.simon.module_monitor import ModuleMonitor as _BaseModuleMonitor


class MindSporeModuleMonitor(_BaseModuleMonitor):
    """
    MindSpore 版 ModuleMonitor，实现具体 hook 注册。

    使用 nn.Cell 的 forward/backward hook 收集张量，
    统计逻辑由基类完成。
    """

    def register_hook(self, module: Any, module_name: str) -> None:
        if not isinstance(module, nn.Cell):
            return

        fwd_hook_fn = self._create_hook(module_name, "forward")
        bwd_hook_fn = self._create_hook(module_name, "backward")

        def fwd_wrapper(cell, inputs, outputs):
            return fwd_hook_fn(cell, inputs, outputs)

        def bwd_wrapper(cell, grad_inputs, grad_outputs):
            return bwd_hook_fn(cell, grad_inputs, grad_outputs)

        self._hooks.append(module.register_forward_hook(fwd_wrapper))
        # register_backward_hook is available on nn.Cell for gradient callbacks
        self._hooks.append(module.register_backward_hook(bwd_wrapper))
