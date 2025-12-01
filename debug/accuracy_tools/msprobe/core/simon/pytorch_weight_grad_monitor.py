from typing import Any, Iterable, Tuple

from msprobe.core.simon.grad_hook_monitor import GradHookMonitor


class PyTorchWeightGradMonitor(GradHookMonitor):
    """
    PyTorch implementation of per-backward (micro-step) weight gradient monitor.

    Uses parameter-level backward hooks to observe each backward call's grad
    tensor before optimizer updates and computes statistics over it.
    """

    def iter_parameters(self, model: Any) -> Iterable[Tuple[str, Any]]:
        if hasattr(model, "named_parameters"):
            yield from model.named_parameters()
