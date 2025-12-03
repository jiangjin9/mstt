from __future__ import annotations

from typing import Any, Dict

from msprobe.core.common.const import Const
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.monitor_v2.base import BaseMonitorV2


class PyTorchOptimizerMonitorV2(BaseMonitorV2):
    """
    PyTorch optimizer monitor for mv_distribution.

    行为对齐 msprobe.pytorch.monitor 中基于 OptimizerMon.fetch_mv 的实现：
      - 通过 OptimizerMonFactory 访问底层 optimizer state（exp_avg / exp_avg_sq）
      - 使用已有的 get_metrics 计算统计量
      - 每个参数+metric_type 输出一行，交给 monitor_v2 的 CSVWriter 处理
    """

    def __init__(self) -> None:
        super().__init__()
        self._optimizer: Any = None
        self._backend: Any = None
        self._param2name: Dict[Any, str] = {}
        self._eps: float = 1e-8

        # 与 optimizer_collect.OptimizerMon 接口对齐的标志位
        self.mv_distribution: bool = True
        self.mg_direction: bool = False
        self.ur_distribution: bool = False

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        self._eps = float(config.get("eps", 1e-8))
        self.mv_distribution = bool(config.get("mv_distribution", True))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if self._optimizer is not None:
            return
        optimizer = optimizer or self._context.get("optimizer")
        model = model or self._context.get("model")
        if optimizer is None or model is None:
            raise ValueError("Model and optimizer must be provided to start PyTorchOptimizerMonitorV2")
        self._optimizer = optimizer
        self._register_params(model)
        self._backend = self._build_backend(optimizer)

    def stop(self) -> None:
        self._optimizer = None
        self._backend = None
        self._param2name.clear()
        self._rows = []

    def collect(self) -> Dict[str, Any] | None:
        if not self.mv_distribution or self._backend is None or not self._param2name:
            return None

        from msprobe.core.monitor.utils import MVResult

        result = self._backend.fetch_mv(self, self._param2name)
        if isinstance(result, MVResult):
            exp_avg_dict, exp_avg_sq_dict = result.exp_avg, result.exp_avg_sq
        else:
            try:
                exp_avg_dict, exp_avg_sq_dict = result[0], result[1]
            except Exception:
                return None

        self._rows = []
        self._record_mv("exp_avg", exp_avg_dict)
        self._record_mv("exp_avg_sq", exp_avg_sq_dict)
        return super().collect()

    def _build_backend(self, optimizer: Any) -> Any:
        from msprobe.pytorch.monitor.optimizer_collect import OptimizerMonFactory

        return OptimizerMonFactory.create_optimizer_mon(optimizer)

    def _register_params(self, model: Any) -> None:
        """
        对齐现有 monitor：基于模型的 named_parameters 建立 param->name 映射。
        """
        self._param2name.clear()
        try:
            for name, param in FmkAdp.named_parameters(model):
                self._param2name[param] = name
        except Exception:
            self._param2name.clear()

    def _record_mv(self, metric_type: str, name2tensor: Dict[str, Any]) -> None:
        if not name2tensor:
            return
        tag2tensor: Dict[str, Any] = {}
        for name, tensor in name2tensor.items():
            if tensor is None or not FmkAdp.is_tensor(tensor):
                continue
            tag2tensor[f"{name}.{metric_type}"] = tensor
        if not tag2tensor:
            return

        from msprobe.pytorch.monitor.module_metric import get_metrics

        stats = get_metrics(self._ops, tag2tensor, self._eps, {})
        if not stats:
            return
        for tag, op_dict in stats.items():
            row = {
                "module_name": tag,
                "hook_type": metric_type,
                "stats": {op: self._detach_stat(val) for op, val in op_dict.items()},
            }
            self._rows.append(row)

    def _detach_stat(self, value: Any) -> Any:
        if value is None or not FmkAdp.is_tensor(value):
            return value
        if FmkAdp.fmk == Const.PT_FRAMEWORK:
            return value.detach()
        try:
            value.stop_gradient = True  # type: ignore[attr-defined]
        except AttributeError:
            pass
        return value


class MindSporeOptimizerMonitorV2(BaseMonitorV2):
    """
    MindSpore optimizer monitor for mv_distribution.

    对齐 mindspore/monitor 中 OptimizerMon.fetch_mv 的用法：
      - 基于 OptimizerMonFactory 访问优化器中 m/v（Adam 一阶/二阶动量）
      - 使用 mindspore.monitor.utils.get_metrics 计算指标
      - 每个参数+metric_type 输出一行，兼容 monitor_v2 的 Writer。
    """

    def __init__(self) -> None:
        super().__init__()
        self._optimizer: Any = None
        self._backend: Any = None
        self._param2name: Dict[Any, str] = {}
        self._eps: float = 1e-8

        self.mv_distribution: bool = True
        self.mg_direction: bool = False
        self.ur_distribution: bool = False

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        self._eps = float(config.get("eps", 1e-8))
        self.mv_distribution = bool(config.get("mv_distribution", True))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if self._optimizer is not None:
            return
        optimizer = optimizer or self._context.get("optimizer")
        model = model or self._context.get("model")
        if optimizer is None or model is None:
            raise ValueError("Model and optimizer must be provided to start MindSporeOptimizerMonitorV2")
        self._optimizer = optimizer
        self._register_params(model)
        self._backend = self._build_backend(optimizer)

    def stop(self) -> None:
        self._optimizer = None
        self._backend = None
        self._param2name.clear()
        self._rows = []

    def collect(self) -> Dict[str, Any] | None:
        if not self.mv_distribution or self._backend is None or not self._param2name:
            return None

        from msprobe.mindspore.common.utils import is_mindtorch

        # 与 mindspore/monitor 对齐：
        # - mindtorch 场景：使用 optimizer_collect.OptimizerMon.fetch_mv
        # - 纯 MindSpore 场景：使用 get_mv_for_ms 从 optimizer.parameters 中直接抓取 m/v
        if is_mindtorch():
            result = self._backend.fetch_mv(self, self._param2name)
            try:
                exp_avg_dict, exp_avg_sq_dict = result[0], result[1]
            except Exception:
                return None
        else:
            exp_avg_dict, exp_avg_sq_dict = self._get_mv_for_ms(self._optimizer)

        self._rows = []
        self._record_mv("exp_avg", exp_avg_dict)
        self._record_mv("exp_avg_sq", exp_avg_sq_dict)
        return super().collect()

    def _build_backend(self, optimizer: Any) -> Any:
        from msprobe.mindspore.monitor.optimizer_collect import OptimizerMonFactory

        return OptimizerMonFactory.create_optimizer_mon(optimizer)

    def _register_params(self, model: Any) -> None:
        self._param2name.clear()
        try:
            for name, param in FmkAdp.named_parameters(model):
                self._param2name[param] = name
        except Exception:
            self._param2name.clear()

    def _get_mv_for_ms(self, opt: Any) -> tuple[Dict[str, Any], Dict[str, Any]]:
        """
        直接复用 mindspore/monitor.module_hook.get_mv_for_ms 的采集语义：
          - 若是纯 MindSpore，optimizer 可能包了一层，需要解出真正的 Cell
          - 从 get_parameters(common_opt) 中抓取名字带 EXP_AVG / EXP_AVG_SQ 的参数
        """
        from msprobe.mindspore.monitor.common_func import is_valid_instance, get_parameters
        from msprobe.core.common.const import MonitorConst
        from msprobe.mindspore.common.log import logger

        if not self.mv_distribution:
            return {}, {}

        common_opt = opt
        if not is_valid_instance(opt):
            common_opt = getattr(opt, "optimizer", None)
            if not is_valid_instance(common_opt):
                logger.warning("MindSporeOptimizerMonitorV2: optimizer is not valid, please check usage")
                return {}, {}

        m_dict: Dict[str, Any] = {}
        v_dict: Dict[str, Any] = {}
        for name, param in get_parameters(common_opt):
            if MonitorConst.EXP_AVG_SQ in name:
                v_dict[name] = param
            elif MonitorConst.EXP_AVG in name:
                m_dict[name] = param

        return m_dict, v_dict

    def _record_mv(self, metric_type: str, name2tensor: Dict[str, Any]) -> None:
        if not name2tensor:
            return
        tag2tensor: Dict[str, Any] = {}
        for name, tensor in name2tensor.items():
            if tensor is None or not FmkAdp.is_tensor(tensor):
                continue
            tag2tensor[f"{name}.{metric_type}"] = tensor
        if not tag2tensor:
            return

        from msprobe.mindspore.monitor.utils import get_metrics

        stats = get_metrics(self._ops, tag2tensor, self._eps, {})
        if not stats:
            return
        for tag, op_dict in stats.items():
            row = {
                "module_name": tag,
                "hook_type": metric_type,
                "stats": {op: self._detach_stat(val) for op, val in op_dict.items()},
            }
            self._rows.append(row)

    def _detach_stat(self, value: Any) -> Any:
        if value is None or not FmkAdp.is_tensor(value):
            return value
        if FmkAdp.fmk == Const.PT_FRAMEWORK:
            return value.detach()
        try:
            value.stop_gradient = True  # type: ignore[attr-defined]
        except AttributeError:
            pass
        return value
