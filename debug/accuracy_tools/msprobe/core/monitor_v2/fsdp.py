# Copyright (c) 2025-2025, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

from __future__ import annotations

from itertools import cycle
from typing import Any, Dict, List

from msprobe.core.common.const import Const, MonitorConst
from msprobe.core.common.framework_adapter import FmkAdp
from msprobe.core.common.log import logger
from msprobe.core.monitor_v2.base import BaseMonitorV2
from msprobe.core.monitor_v2.utils import get_vpp_stage_from_tag, iter_model_chunks


class PyTorchFSDPGradMonitorV2(BaseMonitorV2):
    """
    PyTorch FSDP pre-grad monitor.

    逻辑骨架对齐 msprobe.pytorch.monitor.module_hook 中的 FSDP 实现：
      - 识别 model/list[model] 中的 FSDP1 (use_orig_params=True) 与 FSDP2 场景
      - 通过 origin2squash + flat_prefix_names 还原 flat_param.grad 到原始参数名
      - 在 reduce_scatter 之前采集 pre_grad，并使用 get_metrics 计算统计量

    与 v1 的差异：
      - 不再依赖 name2tag/summary writer，直接以还原后的参数名作为 module_name。
      - 仅实现梯度分布采集（PRE_GRAD），不涉及其它分布或可视化。
    """

    def __init__(self) -> None:
        super().__init__()
        self._eps: float = 1e-8

        # FSDP 相关状态（对应 module_hook.TrainerMon 中同名字段的子集）
        self.fsdp_wrapped_module: bool = False
        self.fsdp2_wrapped_module: bool = False
        self.flat_prefix_names: List[str] = []
        self.flat_prefix_reverse_iter: Any = None
        self.origin2squash: Dict[str, str] = {}

        # patch 恢复用
        self._patched_fsdp1: bool = False
        self._patched_fsdp2: bool = False
        self._orig_post_backward_hook = None
        self._orig_foreach_reduce = None

    def set_config(self, config: Dict[str, Any]) -> None:
        super().set_config(config)
        self.config = config
        self._eps = float(config.get("eps", 1e-8))

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(**context)
        if FmkAdp.fmk != Const.PT_FRAMEWORK:
            return
        if self._patched_fsdp1 or self._patched_fsdp2:
            return

        try:
            import torch
            from torch.distributed.fsdp import FullyShardedDataParallel as FSDP  # type: ignore[import]
        except Exception:
            logger.warning("Failed to import torch or torch.distributed.fsdp, skipping.")
            return

        # 重置 FSDP 状态
        self.fsdp_wrapped_module = False
        self.fsdp2_wrapped_module = False
        self.flat_prefix_names = []
        self.flat_prefix_reverse_iter = None
        self.origin2squash = {}

        # 参考 TrainerMon._register_param_name/_register_chunk 的骨架：
        def _register_chunk(model_chunk: Any, prefix: str) -> None:
            if isinstance(model_chunk, FSDP):
                if not getattr(model_chunk, "_use_orig_params", False):
                    raise ValueError("FSDPGradMonitorV2 only supports FSDP with use_orig_params=True")
                self.fsdp_wrapped_module = True

            for param_name, param in model_chunk.named_parameters():
                if not getattr(param, "requires_grad", True):
                    continue
                # FSDP2: DTensor 表示分布式 shard
                if not self.fsdp2_wrapped_module and param.__class__.__name__ == "DTensor":
                    self.fsdp2_wrapped_module = True

                if self.fsdp_wrapped_module and MonitorConst.FSDP_FLAT_SEP in param_name:
                    flat_prefix_name, _ = param_name.rsplit(MonitorConst.FSDP_FLAT_SEP, 1)
                    if flat_prefix_name not in self.flat_prefix_names:
                        self.flat_prefix_names.append(flat_prefix_name)

                # v2 默认认为所有参数都是 target，不再做 targets/duplicate 过滤
                name = prefix + param_name
                # 记录 flat-name -> 展开后的“逻辑参数名”
                self.origin2squash[param_name] = name

            if self.fsdp_wrapped_module and self.flat_prefix_names:
                # post_backward_hook 调用顺序是反向的，因此使用 reversed
                self.flat_prefix_reverse_iter = cycle(reversed(self.flat_prefix_names))

        has_fsdp = False
        model = model or self._context.get("model")
        if model is None:
            return

        for chunk, prefix in iter_model_chunks(model):
            _register_chunk(chunk, prefix)
            if isinstance(chunk, FSDP):
                has_fsdp = True

        if not has_fsdp:
            # 没有 FSDP，不做任何 patch
            return

        self._patch_fsdp_post_backward_hook()
        self._patch_fsdp2_foreach_reduce()

    def stop(self) -> None:
        if FmkAdp.fmk == Const.PT_FRAMEWORK:
            # 恢复被 patch 的全局 FSDP 函数
            if self._patched_fsdp1 and self._orig_post_backward_hook is not None:
                try:
                    import torch.distributed.fsdp._runtime_utils as _runtime_utils  # type: ignore[import]

                    _runtime_utils._post_backward_hook = self._orig_post_backward_hook
                except Exception as exc:
                    logger.warning(f"[monitor_v2] Failed to restore FSDP1 post_backward_hook: {exc}")
            if self._patched_fsdp2 and self._orig_foreach_reduce is not None:
                try:
                    import torch.distributed.fsdp._fully_shard._fsdp_collectives as _fsdp_collectives

                    _fsdp_collectives.foreach_reduce = self._orig_foreach_reduce
                except Exception as exc:
                    logger.warning(f"[monitor_v2] Failed to restore FSDP2 foreach_reduce: {exc}")

        self._patched_fsdp1 = False
        self._patched_fsdp2 = False
        self._orig_post_backward_hook = None
        self._orig_foreach_reduce = None
        self._rows = []

    def _patch_fsdp_post_backward_hook(self) -> None:
        """
        FSDP1: patch torch.distributed.fsdp._runtime_utils._post_backward_hook.

        参考 module_hook._patch_fsdp_post_backward_hook 的实现，在 backward 完成、
        reduce_scatter 之前采集 flat_param.grad，并通过 origin2squash 还原参数名。
        """
        if not self.fsdp_wrapped_module:
            return
        try:
            import torch.distributed.fsdp._runtime_utils as _runtime_utils  # type: ignore[import]
        except Exception:
            logger.warning("Failed to import torch.distributed.fsdp._runtime_utils, skipping.")
            return

        orig = getattr(_runtime_utils, "_post_backward_hook", None)
        if orig is None:
            return

        def patch_post_backward_hook(_post_backward_hook):
            def wrapper(state, handle, *unused):
                grad_dict: Dict[str, Any] = {}
                flat_param = getattr(handle, "flat_param", None)
                if flat_param is not None and self.flat_prefix_reverse_iter is not None:
                    local_names = getattr(flat_param, "_fqns", []) or []
                    offsets = handle._get_flat_param_offsets()
                    shapes = getattr(flat_param, "_shapes", []) or []
                    grad_tensor = getattr(flat_param, "grad", None)
                    flat_prefix = next(self.flat_prefix_reverse_iter)
                    if grad_tensor is not None:
                        for local_name, (start, end), local_shape in zip(local_names, offsets, shapes):
                            try:
                                grad_clip = grad_tensor[start: end + 1]
                                grad = grad_clip.reshape(local_shape)
                            except Exception as exc:
                                logger.warning(f"[monitor_v2] Failed to reshape grad tensor: {exc}")
                                continue
                            total_name = f"{flat_prefix}{MonitorConst.FSDP_FLAT_SEP}{local_name}"
                            mapped = self.origin2squash.get(total_name)
                            if mapped is None:
                                # 与原逻辑一致：没有映射则跳过
                                continue
                            tag = f"{mapped}.pre_grad"
                            grad_dict[tag] = grad

                if grad_dict:
                    from msprobe.pytorch.monitor.module_metric import get_metrics

                    stats = get_metrics(self._ops, grad_dict, self._eps, {})
                    for tag, op_dict in stats.items():
                        vpp_stage = get_vpp_stage_from_tag(tag)
                        row = {
                            "module_name": tag,
                            "scope": "pre_grad",
                            "stats": {op: self._detach_stat(val) for op, val in op_dict.items()},
                        }
                        if vpp_stage is not None:
                            row["vpp_stage"] = vpp_stage
                        else:
                            row["vpp_stage"] = MonitorConst.DEFAULT_STAGE
                        self._rows.append(row)

                return _post_backward_hook(state, handle, *unused)

            return wrapper

        self._orig_post_backward_hook = orig
        _runtime_utils._post_backward_hook = patch_post_backward_hook(orig)
        self._patched_fsdp1 = True

    def _patch_fsdp2_foreach_reduce(self) -> None:
        """
        FSDP2: patch torch.distributed.fsdp._fully_shard._fsdp_collectives.foreach_reduce.

        参考 module_hook._patch_fsdp2_foreach_reduce，在 reduce 之前采集 unsharded_grads。
        """
        if not self.fsdp2_wrapped_module:
            return
        try:
            import torch.distributed.fsdp._fully_shard._fsdp_collectives as _fsdp_collectives  # type: ignore[import]
        except Exception:
            logger.warning("Failed to import torch.distributed.fsdp._fully_shard._fsdp_collectives, skipping.")
            return

        orig = getattr(_fsdp_collectives, "foreach_reduce", None)
        if orig is None:
            return

        def patch_foreach_reduce(foreach_reduce):
            def wrapper(fsdp_params, unsharded_grads, *unused):
                grad_dict: Dict[str, Any] = {}
                for param, grad in zip(fsdp_params, unsharded_grads):
                    if grad is None:
                        continue
                    param_fqn = getattr(param, "_param_fqn", None)
                    mapped = self.origin2squash.get(param_fqn) if param_fqn is not None else None
                    if mapped is None:
                        continue
                    tag = f"{mapped}.pre_grad"
                    grad_dict[tag] = grad

                if grad_dict:
                    from msprobe.pytorch.monitor.module_metric import get_metrics

                    stats = get_metrics(self._ops, grad_dict, self._eps, {})
                    for tag, op_dict in stats.items():
                        vpp_stage = get_vpp_stage_from_tag(tag)
                        row = {
                            "module_name": tag,
                            "scope": "pre_grad",
                            "stats": {op: self._detach_stat(val) for op, val in op_dict.items()},
                        }
                        if vpp_stage is not None:
                            row["vpp_stage"] = vpp_stage
                        else:
                            row["vpp_stage"] = MonitorConst.DEFAULT_STAGE
                        self._rows.append(row)

                return foreach_reduce(fsdp_params, unsharded_grads, *unused)

            return wrapper

        self._orig_foreach_reduce = orig
        _fsdp_collectives.foreach_reduce = patch_foreach_reduce(orig)
        self._patched_fsdp2 = True

    def _detach_stat(self, value: Any) -> Any:
        if value is None or not FmkAdp.is_tensor(value):
            return value
        if FmkAdp.fmk == Const.PT_FRAMEWORK:
            return value.detach()
        try:
            value.stop_gradient = True  # type: ignore[attr-defined]
        except AttributeError as exc:
            logger.warning(f"[monitor_v2] Failed to set stop_gradient on FSDP tensor: {exc}")
        return value
