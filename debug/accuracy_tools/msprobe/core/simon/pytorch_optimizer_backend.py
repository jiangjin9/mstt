from typing import Any

from msprobe.pytorch.common.log import logger
from msprobe.core.simon.optimizer_backend_base import BaseOptimizerMon


class OptimizerMon(BaseOptimizerMon):
    """
    简化版 PyTorch 优化器监控后端。

    负责从 optimizer.state 中提取梯度与一阶 / 二阶动量，
    形状与 PyTorchOptimizerMonitor 预期一致：
      - fetch_grad -> {param_name: grad_tensor}
      - fetch_mv   -> MvResult(exp_avg, exp_avg_sq, update=None, ratio=None)
    """

    def __init__(self, torch_opt: Any) -> None:
        super().__init__(torch_opt)

    def fetch_mv(self, monitor, param2name):
        """
        通过通用 state 读取逻辑获取 mv。
        """
        return self._fetch_mv_from_state(param2name)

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
    def create_optimizer_mon(optimizer: Any) -> OptimizerMon:
        """
        目前统一返回简化版 OptimizerMon，后续可按需扩展
        （例如识别 ZeRO/FSDP/Megatron 并返回特化实现）。
        """
        return OptimizerMon(optimizer)

