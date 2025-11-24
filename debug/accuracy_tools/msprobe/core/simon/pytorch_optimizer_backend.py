from typing import Any, Dict

from msprobe.pytorch.common.log import logger


class OptimizerMon:
    """
    Base backend for PyTorch optimizers to fetch gradients/momentum values.
    Can be subclassed for Megatron/ZeRO/FSDP specifics.
    """

    def __init__(self, torch_opt: Any) -> None:
        self.torch_opt = torch_opt
        self.fp16_to_fp32_param: Dict[Any, Any] = {}
        self.state: Dict[Any, Any] = {}

    def fetch_grad(self, monitor, param2name: Dict[Any, str]):
        grad_dict: Dict[str, Any] = {}
        for param, name in param2name.items():
            # Skip tensor-parallel duplicates if tp_group is provided.
            if getattr(monitor, "tp_group", None) and hasattr(param, "tensor_model_parallel") and not param.tensor_model_parallel:
                # For non-parallel params, only rank0 holds the gradient.
                try:
                    import torch.distributed as dist
                    if dist.get_rank(group=monitor.tp_group) != 0:
                        continue
                except Exception:
                    pass
            grad = param.main_grad if monitor.params_have_main_grad else param.grad
            if grad is None:
                continue
            grad_dict[name] = grad
        return grad_dict

    def fetch_mv(self, monitor, param2name: Dict[Any, str]):
        if not self.state:
            self._get_state()
        exp_avg_dict: Dict[str, Any] = {}
        exp_avg_sq_dict: Dict[str, Any] = {}
        for param, name in param2name.items():
            state = self._get_state_for_param(param)
            if "exp_avg" in state:
                exp_avg_dict[name] = state["exp_avg"]
            if "exp_avg_sq" in state:
                exp_avg_sq_dict[name] = state["exp_avg_sq"]
        return type("MvResult", (), {"exp_avg": exp_avg_dict, "exp_avg_sq": exp_avg_sq_dict, "update": None, "ratio": None})

    def _get_state_for_param(self, param: Any) -> Dict[str, Any]:
        return self.state.get(param, {})

    def _get_state(self):
        try:
            if hasattr(self.torch_opt, "param_to_cpu_states_map"):
                self.state.update(self.torch_opt.param_to_cpu_states_map)
            elif hasattr(self.torch_opt, "state"):
                self.state.update(self.torch_opt.state)
            elif hasattr(self.torch_opt, "optimizer") and hasattr(self.torch_opt.optimizer, "state"):
                self.state.update(self.torch_opt.optimizer.state)
        except Exception as exc:
            logger.warning(f"failed to fetch optimizer state: {exc}")


class DeepSpeedZeroOptimizerMon(OptimizerMon):
    def __init__(self, torch_opt: Any, stage: str):
        super().__init__(torch_opt)
        self.stage = stage
        self.param2group: Dict[Any, int] = {}
        self.param2index: Dict[int, Dict[Any, int]] = {}
        self._build_partition_maps()

    def _build_partition_maps(self):
        try:
            if not hasattr(self.torch_opt, "bf16_groups"):
                return
            for group_idx, group in enumerate(self.torch_opt.bf16_groups):
                for idx, param in enumerate(group):
                    self.param2group[param] = group_idx
                    self.param2index.setdefault(group_idx, {})[param] = idx
        except Exception as exc:
            logger.warning(f"failed to build ZeRO partition maps: {exc}")

    def _get_state_for_param(self, param: Any) -> Dict[str, Any]:
        state = super()._get_state_for_param(param)
        return state

    def fetch_grad(self, monitor, param2name: Dict[Any, str]):
        grad_dict: Dict[str, Any] = {}
        for param, name in param2name.items():
            grad = param.grad
            if grad is None:
                continue
            grad_dict[name] = grad
        return grad_dict


class MegatronOptimizerMon(OptimizerMon):
    def fetch_grad(self, monitor, param2name: Dict[Any, str]):
        grad_dict: Dict[str, Any] = {}
        for param, name in param2name.items():
            grad = param.main_grad if hasattr(param, "main_grad") else param.grad
            if grad is None:
                continue
            grad_dict[name] = grad
        return grad_dict


class FSDPOptimizerMon(OptimizerMon):
    """
    FSDP optimizers typically hold flattened params; fallback to direct grad/state access.
    """

    def fetch_grad(self, monitor, param2name: Dict[Any, str]):
        grad_dict: Dict[str, Any] = {}
        for param, name in param2name.items():
            grad = getattr(param, "grad", None)
            if grad is None:
                continue
            grad_dict[name] = grad
        return grad_dict

    def _get_state_for_param(self, param: Any) -> Dict[str, Any]:
        # FSDP may wrap params; try unwrapping.
        state = super()._get_state_for_param(param)
        if state:
            return state
        # Some FSDP optimizers use param._fqname or _is_fsdp_param mapping; fall back to base.
        return state


class OptimizerMonFactory:
    @staticmethod
    def create_optimizer_mon(optimizer: Any) -> OptimizerMon:
        opt_cls = optimizer.__class__.__name__
        if "DeepSpeedZero" in opt_cls:
            stage = getattr(optimizer, "zero_stage", None) or getattr(optimizer, "stage", None) or ""
            return DeepSpeedZeroOptimizerMon(optimizer, stage=str(stage))
        if "Megatron" in opt_cls or hasattr(optimizer, "fp32_from_float16_groups"):
            return MegatronOptimizerMon(optimizer)
        if "FSDP" in opt_cls or hasattr(optimizer, "fsdp"):
            return FSDPOptimizerMon(optimizer)
        return OptimizerMon(optimizer)
