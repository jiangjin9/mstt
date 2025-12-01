from collections import defaultdict
from typing import Any, Dict

from msprobe.core.simon.optimizer_monitor import OptimizerMonitor
from msprobe.core.simon.mindspore_optimizer_backend import OptimizerMonFactory as MsOptimizerMonFactory
from msprobe.mindspore.monitor.common_func import get_parameters
from msprobe.mindspore.common.utils import is_mindtorch
from msprobe.mindspore.common.log import logger


class MindSporeOptimizerMonitor(OptimizerMonitor):
    """
    MindSpore 优化器监控。

    对齐 mindspore/monitor 中 optimizer 采集的关键行为：
    - 使用 get_parameters 获取 (name, param)
    - mindtorch 场景 patch optimizer.step
    - 原生 MindSpore 场景 patch optimizer.construct
    - 在每次调用前后收集梯度和动量，并按 name/op/value 输出
    """

    def __init__(self) -> None:
        super().__init__()
        self.optimizer_context = defaultdict(lambda: type("Ctx", (object,), {"step": 0, "metric_dict": {}}))
        self.pre_step_hooks = []
        self.post_step_hooks = []
        # opt_cls -> (method_name, original_fn)
        self._patched_classes: Dict[type, Any] = {}

    def build_backend(self, optimizer: Any):
        return MsOptimizerMonFactory.create_optimizer_mon(optimizer)

    def _register_param_name(self, model: Any) -> None:
        """
        覆盖基类实现，使用 MindSpore 的 get_parameters 获取 (name, param)。
        get_parameters 内部已根据 mindtorch/native 区分实现。
        """
        self.param2name.clear()
        self.name2param.clear()
        for name, param in get_parameters(model):
            self.param2name[param] = name
            self.name2param[name] = param

    def start(self, model: Any = None, optimizer: Any = None, **context: Any) -> None:
        self.set_context(model=model, optimizer=optimizer, **context)
        model = model or self._context.get("model")
        optimizer = optimizer or self._context.get("optimizer")
        if model is None or optimizer is None:
            raise ValueError("Model and optimizer must be provided to start MindSporeOptimizerMonitor")
        self.optimizer_mon = self.build_backend(optimizer)
        self._register_param_name(model)
        self.hook_optimizer(optimizer)

    def hook_optimizer(self, optimizer: Any) -> None:
        self.pre_step_hooks.append(self.optimizer_pre_step_hook)
        self.post_step_hooks.append(self.optimizer_post_step_hook)

        opt_cls = optimizer.__class__
        # mindtorch: 使用 step；原生 MindSpore: 使用 construct
        if is_mindtorch():
            method_name = "step"
            target_fn = getattr(opt_cls, "step", None)
        else:
            method_name = "construct"
            target_fn = getattr(opt_cls, "construct", None)

        if target_fn is None:
            logger.warning(f"MindSporeOptimizerMonitor: optimizer has no '{method_name}' method, skip hooking")
            return

        def patch_method(func, opt):
            def wrapper(*args, **kwargs):
                for hook in self.pre_step_hooks:
                    hook(opt, args, kwargs)
                out = func(*args, **kwargs)
                for hook in self.post_step_hooks:
                    hook(opt, args, kwargs)
                ctx = self.optimizer_context[opt]
                ctx.step += 1
                return out

            return wrapper

        if opt_cls not in self._patched_classes:
            self._patched_classes[opt_cls] = (method_name, target_fn)
            setattr(opt_cls, method_name, patch_method(target_fn, optimizer))

    def optimizer_pre_step_hook(self, optimizer: Any, args, kwargs) -> None:
        ctx = self.optimizer_context[optimizer]
        grad_dict = self.optimizer_mon.fetch_grad(self, self.param2name)
        mv_result = self.optimizer_mon.fetch_mv(self, self.param2name)
        ctx.param_exp_avg = getattr(mv_result, "exp_avg", {})
        ctx.param_exp_avg_sq = getattr(mv_result, "exp_avg_sq", {})

        self._generate_wgrad_metrics(grad_dict, ctx)
        self._generate_mv_metrics(ctx)
        self._generate_param_metrics(ctx, stage="pre")

    def optimizer_post_step_hook(self, optimizer: Any, args, kwargs) -> None:
        ctx = self.optimizer_context[optimizer]
        self._generate_param_metrics(ctx, stage="post")

    def _get_metrics(self, tag_tensor_map: Dict[str, Any], target_dict: Dict[str, Dict[str, float]]) -> None:
        for tag, tensor in tag_tensor_map.items():
            if tensor is None:
                continue
            stats = self._compute_stats(tensor)
            for op_name, value in stats.items():
                target_dict.setdefault(op_name, {})[tag] = value

    def _generate_wgrad_metrics(self, grad_dict: Dict[str, Any], ctx) -> None:
        if not self.config.get("wg_distribution", False):
            return
        ctx.metric_dict.setdefault("grad", {})
        self._get_metrics(grad_dict, ctx.metric_dict["grad"])

    def _generate_mv_metrics(self, ctx) -> None:
        if not self.config.get("mv_distribution", False):
            return
        ctx.metric_dict.setdefault("exp_avg", {})
        ctx.metric_dict.setdefault("exp_avg_sq", {})
        self._get_metrics(getattr(ctx, "param_exp_avg", {}), ctx.metric_dict["exp_avg"])
        self._get_metrics(getattr(ctx, "param_exp_avg_sq", {}), ctx.metric_dict["exp_avg_sq"])

    def _generate_param_metrics(self, ctx, stage: str) -> None:
        if not self.config.get("param_distribution", False):
            return
        param_dict = {name: param for name, param in self.name2param.items()}
        metric_key = f"param_{stage}"
        ctx.metric_dict.setdefault(metric_key, {})
        self._get_metrics(param_dict, ctx.metric_dict[metric_key])

    def collect(self):
        rows = []
        for optimizer, ctx in self.optimizer_context.items():
            # ctx.metric_dict 结构：
            # {
            #   "grad": {"min": {param_name: val, ...}, "max": {...}, ...},
            #   "exp_avg": {...},
            #   "param_pre": {...},
            #   ...
            # }
            # 为了与 ModuleMonitor 的输出格式对齐，这里按
            #   一行 = 一个参数在某个 metric_group 下的多种统计值
            # 的形式展开：
            #   {
            #       "param_name": "...",
            #       "metric_type": "grad" / "exp_avg" / ...,
            #       "min": ...,
            #       "max": ...,
            #       "mean": ...,
            #       ...
            #   }
            for metric_group, metric_values in ctx.metric_dict.items():
                # 收集所有参与该 metric_group 的参数名
                param_names = set()
                for _, name2value in metric_values.items():
                    param_names.update(name2value.keys())

                for name in param_names:
                    stats = {}
                    for op_name, name2value in metric_values.items():
                        if name not in name2value:
                            continue
                        stats[op_name] = float(name2value[name])
                    if not stats:
                        continue
                    row = {
                        "param_name": name,
                        "metric_type": metric_group,
                    }
                    row.update(stats)
                    rows.append(row)
            ctx.metric_dict.clear()
        if not rows:
            return None
        slug = getattr(self, "slug", "optimizer")
        step_provider = self._context.get("step_provider")
        step = step_provider() if callable(step_provider) else None
        rank = self._context.get("rank", None)
        return {
            "monitor": "optimizer",
            "slug": slug,
            "rank": rank,
            "step": step,
            "rows": rows,
        }

    def stop(self) -> None:
        for opt_cls, original in self._patched_classes.items():
            try:
                method_name, fn = original
                setattr(opt_cls, method_name, fn)
            except Exception:
                pass
        self._patched_classes.clear()
        self.pre_step_hooks.clear()
        self.post_step_hooks.clear()
        self.optimizer_context.clear()
