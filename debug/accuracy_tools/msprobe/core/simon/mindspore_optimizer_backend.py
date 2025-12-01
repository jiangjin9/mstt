from typing import Any, Dict

from msprobe.mindspore.common.log import logger
from msprobe.mindspore.common.utils import is_mindtorch
from msprobe.mindspore.monitor.common_func import is_valid_instance, get_parameters
from msprobe.core.common.const import MonitorConst
from msprobe.core.simon.optimizer_backend_base import BaseOptimizerMon


class OptimizerMon(BaseOptimizerMon):
    """
    MindSpore 优化器监控后端的轻量适配版。

    对齐 mindspore monitor 的逻辑：
      - 纯 MindSpore 场景下，从 optimizer 的 Parameter 中获取 mv；
      - mindtorch 场景下，从 optimizer.state 中获取 mv；

    `MindSporeOptimizerMonitor` 依赖的接口：
        - fetch_grad -> {param_name: grad_tensor}
        - fetch_mv   -> MvResult(exp_avg, exp_avg_sq, update=None, ratio=None)
    """

    def __init__(self, optim: Any) -> None:
        super().__init__(optim)

    def fetch_mv(self, monitor, params2name: Dict[Any, str]):
        """
        获取一阶 / 二阶动量。

        - 纯 MindSpore 场景：参考 module_hook.get_mv_for_ms 的实现，
          从 optimizer 的 Parameter 中查找带有 `EXP_AVG` / `EXP_AVG_SQ`
          标记的参数（即 mv 存在于 optimizer 的 parameter 中）。
        - mindtorch / 适配层场景：回退到 BaseOptimizerMon 的 state 读取逻辑。
        """
        if not is_mindtorch():
            common_opt = self.optim
            if not is_valid_instance(common_opt):
                inner_opt = getattr(self.optim, "optimizer", None)
                if inner_opt is None or not is_valid_instance(inner_opt):
                    logger.warning(
                        "Optimizer is not a valid MindSpore Cell, "
                        "fallback to state-based mv fetch."
                    )
                    return self._fetch_mv_from_state(params2name)
                common_opt = inner_opt

            exp_avg_dict: Dict[str, Any] = {}
            exp_avg_sq_dict: Dict[str, Any] = {}
            for name, param in get_parameters(common_opt):
                if MonitorConst.EXP_AVG_SQ in name:
                    exp_avg_sq_dict[name] = param
                elif MonitorConst.EXP_AVG in name:
                    exp_avg_dict[name] = param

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

        # mindtorch 等场景走通用 state 字典逻辑
        return self._fetch_mv_from_state(params2name)

    def _get_state(self) -> None:
        """
        尝试从几种常见属性上拿到 optimizer.state。
        """
        try:
            opt = self.optim
            if hasattr(opt, "param_to_cpu_states_map"):
                self.state.update(opt.param_to_cpu_states_map)
            elif hasattr(opt, "state"):
                self.state.update(opt.state)
            elif hasattr(opt, "optimizer") and hasattr(opt.optimizer, "state"):
                self.state.update(opt.optimizer.state)
        except Exception as exc:
            logger.warning(f"failed to fetch optimizer state: {exc}")


class OptimizerMonFactory:
    @staticmethod
    def create_optimizer_mon(optim: Any) -> OptimizerMon:
        """
        目前统一返回简化版 OptimizerMon，后续可按需扩展
        （例如识别 ZeRO / Megatron 并返回特化实现）。
        """
        return OptimizerMon(optim)

