from typing import Any, Iterable, Tuple

from msprobe.core.simon.grad_hook_monitor import GradHookMonitor
from msprobe.mindspore.monitor.common_func import get_parameters


class MindSporeWeightGradMonitor(GradHookMonitor):
    """
    MindSpore implementation of per-backward (micro-step) weight gradient monitor.

    Uses parameter-level backward hooks (via get_parameters(model)) to observe
    each backward call's grad tensor and compute statistics over it.
    """

    def iter_parameters(self, model: Any) -> Iterable[Tuple[str, Any]]:
        yield from get_parameters(model)
