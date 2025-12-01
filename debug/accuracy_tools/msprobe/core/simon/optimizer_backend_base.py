from typing import Any, Dict


class BaseOptimizerMon:
    """
    Shared scaffold for framework-specific optimizer monitors.

    Provides common implementations for:
      - Gradient collection (fetch_grad)
      - State-based mv collection (_fetch_mv_from_state)

    Subclasses must implement:
      - _get_state(self) -> None
        to populate self.state from the framework-specific optimizer.
    """

    def __init__(self, optim: Any) -> None:
        self.optim = optim
        self.state: Dict[Any, Any] = {}

    def fetch_grad(self, monitor, param2name: Dict[Any, str]):
        """
        Returns {param_name: grad_tensor}, choosing between main_grad / grad
        based on `monitor.params_have_main_grad`.
        """
        grad_dict: Dict[str, Any] = {}
        for param, name in param2name.items():
            grad = getattr(param, "main_grad", None) if getattr(
                monitor, "params_have_main_grad", False
            ) else getattr(param, "grad", None)
            if grad is None:
                continue
            grad_dict[name] = grad
        return grad_dict

    def _get_state(self) -> None:  # pragma: no cover - to be provided by subclasses
        raise NotImplementedError

    def _fetch_mv_from_state(self, param2name: Dict[Any, str]):
        """
        Generic mv reader from optimizer.state-style mappings.
        This is mainly used in adapter / mindtorch / PyTorch-style scenarios.
        """
        if not self.state:
            self._get_state()

        exp_avg_dict: Dict[str, Any] = {}
        exp_avg_sq_dict: Dict[str, Any] = {}

        for param, name in param2name.items():
            state = self.state.get(param, {})
            exp_avg = state.get("exp_avg", state.get("momentum", state.get("m", None)))
            exp_avg_sq = state.get("exp_avg_sq", state.get("variance", state.get("v", None)))
            if exp_avg is not None:
                exp_avg_dict[name] = exp_avg
            if exp_avg_sq is not None:
                exp_avg_sq_dict[name] = exp_avg_sq

        MvResult = type(
            "MvResult",
            (object,),
            {"exp_avg": None, "exp_avg_sq": None, "update": None, "ratio": None},
        )
        mv = MvResult()
        mv.exp_avg = exp_avg_dict
        mv.exp_avg_sq = exp_avg_sq_dict
        mv.update = None
        mv.ratio = None
        return mv

