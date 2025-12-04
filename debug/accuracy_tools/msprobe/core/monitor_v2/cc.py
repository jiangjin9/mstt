from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List

from msprobe.core.common.const import Const
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.monitor_v2.base import BaseMonitorV2


class _PTCCContextV2:
    """
    Lightweight communication context for PyTorch cc_distribution monitor_v2.

    结构与 pytorch.monitor.module_hook.CommunicationContext 一致：
      - data: {tag: {op: aggregated_tensor_or_scalar}}
      - aggregate(): 对同一 tag/op 下的多次调用做聚合（min/max/mean/...）
    """

    def __init__(self) -> None:
        self.data: Dict[str, Dict[str, Any]] = {}

    @staticmethod
    def _agg(data: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        from msprobe.pytorch.monitor.distributed.wrap_distributed import op_aggregate

        aggregated_data: Dict[str, Dict[str, Any]] = {}
        for tag, op2tensorlist in data.items():
            aggregated_data[tag] = {}
            for op, tensorlist in op2tensorlist.items():
                aggregated_data[tag][op] = op_aggregate(op, tensorlist)
        return aggregated_data

    def reset(self) -> None:
        self.data = {}

    def aggregate(self) -> None:
        self.data = self._agg(self.data)


class PyTorchCCMonitorV2(BaseMonitorV2):
    """
    PyTorch 通信算子监控（cc_distribution）的 v2 实现。

    行为骨架对齐 pytorch/monitor 中 cc_distribution 部分：
      - 使用 wrap_distributed.create_hooks / ApiRegistry 重载 torch.distributed 通信 API
      - 针对指定调用栈（cc_codeline）捕获通信输入/输出 tensor
      - 使用 get_metrics 计算统计量，并在每个 step 的 collect() 中输出 rows

    与 v1 的差异：
      - 不再使用 summary_writer，直接通过 monitor_v2 的 CSVWriter 写出。
      - 不在这里处理 stack 日志写盘，仅保留 cc_log_only 下的栈记录能力。
    """

    def __init__(self) -> None:
        super().__init__()
        self._patched: bool = False
        self._cc_handles: List[Any] = []
        self.cc_context: Dict[str, _PTCCContextV2] = defaultdict(_PTCCContextV2)

        # cc 配置
        self.cc_codeline: List[str] = []
        self.cc_log_only: bool = False
        self.cc_pre_hook: bool = False
        self.cc_logged_stack: Dict[str, set] = defaultdict(set)
        # 与 TrainerMon 保持同名，供 create_hooks 使用
        self.module_rank_list: List[int] = []

    @property
    def ops(self) -> List[str]:
        # 供 wrap_distributed.create_hooks 使用
        return self._ops

    def set_config(self, config: Dict[str, Any]) -> None:
        """
        配置示例（monitors.cc）：
          {
            "enabled": true,
            "ops": ["min", "max", "mean", "norm", "nans"],
            "eps": 1e-8,
            "cc_codeline": [],
            "cc_log_only": false,
            "cc_pre_hook": false,
            "module_ranks": []
          }
        """
        super().set_config(config)
        self.config = config
        # 兼容旧 cc_distribution 结构：如果嵌套提供，则取内部 dict
        cc_cfg = config.get("cc_distribution", config)
        self.cc_codeline = cc_cfg.get("cc_codeline", [])
        self.cc_log_only = bool(cc_cfg.get("cc_log_only", False))
        self.cc_pre_hook = bool(cc_cfg.get("cc_pre_hook", False))
        self.module_rank_list = list(cc_cfg.get("module_ranks", []))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if FmkAdp.fmk != Const.PT_FRAMEWORK:
            return
        if self._patched:
            return

        # 仅在分布式环境下挂通信 hook
        try:
            import torch.distributed as dist  # type: ignore[import]
        except Exception:
            return
        if not dist.is_initialized():
            return

        from msprobe.pytorch.monitor.distributed.wrap_distributed import (
            api_register,
            create_hooks,
        )

        pre_hooks, post_hooks = create_hooks(context=self.cc_context, monitor=self)
        # 如果当前 rank 不在 module_rank_list，create_hooks 会返回空列表。
        self._cc_handles = api_register.initialize_hook(pre_hooks, post_hooks)
        api_register.redirect_api()
        self._patched = True

    def stop(self) -> None:
        if FmkAdp.fmk == Const.PT_FRAMEWORK and self._patched:
            try:
                from msprobe.pytorch.monitor.distributed.wrap_distributed import api_register

                api_register.restore_api()
            except Exception:
                pass
        self._patched = False
        self._cc_handles = []
        for _, ctx in self.cc_context.items():
            ctx.reset()
        self.cc_context.clear()
        self._rows = []

    def collect(self) -> Dict[str, Any] | None:
        """
        聚合各通信算子的监控数据，并转为 rows。
        """
        if not self._patched or not self.cc_context:
            return None

        metric_dict: Dict[str, Dict[str, Any]] = {}
        for ctx in self.cc_context.values():
            ctx.aggregate()
            # 与 TrainerMon 中的行为一致：后写入的 op/tag 覆盖前面的同名项
            for tag, op2val in ctx.data.items():
                metric_dict.setdefault(tag, {}).update(op2val)
            ctx.reset()

        if not metric_dict:
            return None

        self._rows = []
        for tag, op2val in metric_dict.items():
            row = {
                "module_name": tag,
                "hook_type": "comm",
                "stats": op2val,
            }
            self._rows.append(row)

        return super().collect()


class _MSCCContextV2:
    """
    MindSpore 版本的通信 context，结构与 _PTCCContextV2 相同，
    但使用 mindspore.wrap_distributed.op_aggregate。
    """

    def __init__(self) -> None:
        self.data: Dict[str, Dict[str, Any]] = {}

    @staticmethod
    def _agg(data: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        from msprobe.mindspore.monitor.distributed.wrap_distributed import op_aggregate

        aggregated_data: Dict[str, Dict[str, Any]] = {}
        for tag, op2tensorlist in data.items():
            aggregated_data[tag] = {}
            for op, tensorlist in op2tensorlist.items():
                aggregated_data[tag][op] = op_aggregate(op, tensorlist)
        return aggregated_data

    def reset(self) -> None:
        self.data = {}

    def aggregate(self) -> None:
        self.data = self._agg(self.data)


class MindSporeCCMonitorV2(BaseMonitorV2):
    """
    MindSpore 通信算子监控（cc_distribution）的 v2 实现。

    骨架对齐 mindspore/monitor.module_hook 中 cc_distribution 的逻辑。
    """

    def __init__(self) -> None:
        super().__init__()
        self._patched: bool = False
        self._cc_handles: List[Any] = []
        self.cc_context: Dict[str, _MSCCContextV2] = defaultdict(_MSCCContextV2)

        self.cc_codeline: List[str] = []
        self.cc_log_only: bool = False
        self.cc_pre_hook: bool = False
        self.cc_logged_stack: Dict[str, set] = defaultdict(set)
        self.module_rank_list: List[int] = []

    @property
    def ops(self) -> List[str]:
        return self._ops

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        cc_cfg = config.get("cc_distribution", config)
        self.cc_codeline = cc_cfg.get("cc_codeline", [])
        self.cc_log_only = bool(cc_cfg.get("cc_log_only", False))
        self.cc_pre_hook = bool(cc_cfg.get("cc_pre_hook", False))
        self.module_rank_list = list(cc_cfg.get("module_ranks", []))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if FmkAdp.fmk != Const.MS_FRAMEWORK:
            return
        if self._patched:
            return

        try:
            from mindspore import communication  # type: ignore[import]
        except Exception:
            return
        if not getattr(communication, "GlobalComm", None) or not communication.GlobalComm.INITED:
            return

        from msprobe.mindspore.monitor.distributed.wrap_distributed import (
            api_register,
            create_hooks,
        )

        pre_hooks, post_hooks = create_hooks(context=self.cc_context, monitor=self)
        self._cc_handles = api_register.initialize_hook(pre_hooks, post_hooks)
        api_register.redirect_api()
        self._patched = True

    def stop(self) -> None:
        if FmkAdp.fmk == Const.MS_FRAMEWORK and self._patched:
            try:
                from msprobe.mindspore.monitor.distributed.wrap_distributed import api_register

                api_register.restore_api()
            except Exception:
                pass
        self._patched = False
        self._cc_handles = []
        for _, ctx in self.cc_context.items():
            ctx.reset()
        self.cc_context.clear()
        self._rows = []

    def collect(self) -> Dict[str, Any] | None:
        if not self._patched or not self.cc_context:
            return None

        metric_dict: Dict[str, Dict[str, Any]] = {}
        for ctx in self.cc_context.values():
            ctx.aggregate()
            for tag, op2val in ctx.data.items():
                metric_dict.setdefault(tag, {}).update(op2val)
            ctx.reset()

        # reset communication op call index for next step
        try:
            from msprobe.mindspore.monitor.distributed.wrap_distributed import api_register

            api_register.reset_idx()
        except Exception:
            pass

        if not metric_dict:
            return None

        self._rows = []
        for tag, op2val in metric_dict.items():
            row = {
                "module_name": tag,
                "hook_type": "comm",
                "stats": op2val,
            }
            self._rows.append(row)

        return super().collect()

