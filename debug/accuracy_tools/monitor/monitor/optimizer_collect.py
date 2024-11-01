from abc import ABC, abstractmethod
from collections import defaultdict, namedtuple
import torch
import torch.distributed as dist

from monitor.utils import print_warn_log


def print_rank_0(message):
    if dist.is_initialized():
        if dist.get_rank() == 0:
            print(message)
    else:
        print(message)


MVResult = namedtuple('MVResult', ("exp_avg", "exp_avg_sq", "update", "ratio"))


class OptimizerMon(ABC):
    wrapped_optimizer = None

    @classmethod
    def set_wrapped_optimizer(cls, wrapped_optimizer):
        cls.wrapped_optimizer = wrapped_optimizer

    @abstractmethod
    def fetch_mv(self, monitor, torch_opt, params2name):
        pass


class MixPrecisionOptimizerMon(OptimizerMon):
    def __init__(self) -> None:
        self.fp16_to_fp32_param = {}

    # parameter tensors we want to monitor and their names are in params2name_dict
    # base_optimizer is pytorch optimizer, wrapped_optimizer is a normal object with  base_optimizer
    def fetch_mv(self, monitor, torch_opt, params2name):
        mix_prec_opt = self.wrapped_optimizer

        if not self.fp16_to_fp32_param and mix_prec_opt is not None:
            for fp16_group, fp32_group in zip(mix_prec_opt.float16_groups, mix_prec_opt.fp32_from_float16_groups):
                for fp16_param, fp32_param in zip(fp16_group, fp32_group):
                    self.fp16_to_fp32_param[fp16_param] = fp32_param
        return self._fetch_mv_in_adam(params2name, torch_opt, monitor)

    def _fetch_mv_in_adam(self, params2name, torch_opt, monitor):
        exp_avg_dict = defaultdict(float)
        exp_avg_sq_dict = defaultdict(float)
        update_dict = defaultdict()
        ratio_dict = defaultdict()

        for param, name in params2name.items():
            if param in self.fp16_to_fp32_param:
                param = self.fp16_to_fp32_param[param]
            
            if param in torch_opt.state:
                state_param = torch_opt.state.get(param, None)
                exp_avg = state_param.get("exp_avg", None)
                exp_avg_sq = state_param.get("exp_avg_sq", None)
                if exp_avg is None or exp_avg_sq is None:
                    print_warn_log(f"exp_avg or exp_avg_sq of {name} is None, maybe something wrong happened.")
                    continue
                if monitor.mv_distribution:
                    exp_avg_dict[name] = exp_avg
                    exp_avg_sq_dict[name] = exp_avg_sq
                if monitor.mg_direction:
                    exp_avg_dict[name] = exp_avg
                if monitor.ur_distribution:
                    update_dict[name] = exp_avg / (torch.sqrt(exp_avg_sq) + torch_opt.defaults['eps'])
                    ratio_dict[name] = (exp_avg / torch.sqrt(exp_avg_sq)).nan_to_num(0)
                    monitor.update_heatmap_visualizer[name].pre_cal(update_dict[name])
                    monitor.ratio_heatmap_visualizer[name].pre_cal(ratio_dict[name])
        return MVResult(exp_avg=exp_avg_dict, exp_avg_sq=exp_avg_sq_dict, update=update_dict, ratio=ratio_dict)


class MegatronDistributedOptimizerMon(MixPrecisionOptimizerMon):
    def fetch_mv(self, monitor, torch_opt, params2name):
        mix_prec_opt = self.wrapped_optimizer
        if not (hasattr(mix_prec_opt, "model_float16_groups") and hasattr(mix_prec_opt, "shard_fp32_from_float16_groups")):
            raise Exception("megatron distributed optimizer should have model_float16_groups and shard_fp32_from_float16_groups, \
                             if not, please check megatron-lm version")
        if not self.fp16_to_fp32_param and mix_prec_opt is not None:
            for fp16_group, shard_fp32_group in zip(mix_prec_opt.model_float16_groups, mix_prec_opt.shard_fp32_from_float16_groups):
                for fp16_param, shard_fp32_param in zip(fp16_group, shard_fp32_group):
                    self.fp16_to_fp32_param[fp16_param] = shard_fp32_param

        return self._fetch_mv_in_adam(params2name, torch_opt, monitor)


class MegatronFP32OptimizerMon(OptimizerMon):
    def fetch_mv(self, monitor, torch_opt, params2name):
        exp_avg_dict = defaultdict(float)
        exp_avg_sq_dict = defaultdict(float)
        update_dict = defaultdict()
        ratio_dict = defaultdict()

        for param, name in params2name.items():
            if param in torch_opt.state:
                state_param = torch_opt.state.get(param, None)
                exp_avg = state_param.get("exp_avg", None)
                exp_avg_sq = state_param.get("exp_avg_sq", None)
                if exp_avg is None or exp_avg_sq is None:
                    print_warn_log(f"exp_avg or exp_avg_sq of {name} is None, maybe something wrong happened.")
                    continue
                if monitor.mv_distribution:
                    exp_avg_dict[name] = exp_avg
                    exp_avg_sq_dict[name] = exp_avg_sq
                if monitor.mg_direction:
                    exp_avg_dict[name] = exp_avg
                if monitor.ur_distribution:
                    update_dict[name] = exp_avg / (torch.sqrt(exp_avg_sq) + torch_opt.defaults['eps'])
                    ratio_dict[name] = (exp_avg / torch.sqrt(exp_avg_sq)).nan_to_num(0)
                    monitor.update_heatmap_visualizer[name].pre_cal(update_dict[name])
                    monitor.ratio_heatmap_visualizer[name].pre_cal(ratio_dict[name])
        return MVResult(exp_avg=exp_avg_dict, exp_avg_sq=exp_avg_sq_dict, update=update_dict, ratio=ratio_dict)


class DummyOptimizerMon(OptimizerMon):
    def fetch_mv(self, monitor, torch_opt, params2name):
        return MVResult(exp_avg=None, exp_avg_sq=None, update=None, ratio=None)


class OptimizerMonFactory:
    @staticmethod
    def create_optimizer_mon(opt_ty: str):
        if opt_ty == "Megatron_Float16OptimizerWithFloat16Params":
            return MixPrecisionOptimizerMon()
        if opt_ty == "Megatron_DistributedOptimizer":
            return MegatronDistributedOptimizerMon()
        if opt_ty == "Megatron_FP32Optimizer":
            return MegatronFP32OptimizerMon()
        if opt_ty is None or opt_ty == "unknown":
            return DummyOptimizerMon()
        raise Exception("opt_ty should be Megatron_Float16OptimizerWithFloat16Params or Megatron_DistributedOptimizer or None or unknown")
