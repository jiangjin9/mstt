import torch
from collections import defaultdict
from typing import Any, Dict

from msprobe.core.simon.optimizer_monitor import OptimizerMonitor
from msprobe.core.simon.pytorch_optimizer_backend import OptimizerMonFactory


class PyTorchWeightGradMonitor(OptimizerMonitor):
    """
    Monitor for unreduced weight gradients; reduced metrics stay in OptimizerMonitor.
    """

    def __init__(self):
        super().__init__()
        self.grad_context = defaultdict(lambda: {"rows": []})
        self.pre_step_hooks = []
        self._patched_classes = {}

    def build_backend(self, optimizer):
        return OptimizerMonFactory.create_optimizer_mon(optimizer)

    def start(self, model=None, optimizer=None, **context):
        self.set_context(model=model, optimizer=optimizer, **context)
        self.tp_group = self._context.get("tp_group")
        model = model or self._context.get("model")
        optimizer = optimizer or self._context.get("optimizer")
        if model is None or optimizer is None:
            raise ValueError("Model and optimizer must be provided to start PyTorchWeightGradMonitor")
        if self.optimizer_mon is None:
            self.optimizer_mon = self.build_backend(optimizer)
        self._register_param_name(model)
        self.hook_optimizer(optimizer)

    def hook_optimizer(self, optimizer):
        self.pre_step_hooks.append(self.optimizer_pre_step_hook)

        def patch_step(func, optimizer):
            def wrapper(*args, **kwargs):
                for hook in self.pre_step_hooks:
                    hook(optimizer, args, kwargs)
                return func(*args, **kwargs)
            return wrapper

        opt_cls = optimizer.__class__
        if opt_cls not in self._patched_classes:
            self._patched_classes[opt_cls] = opt_cls.step
            opt_cls.step = patch_step(opt_cls.step, optimizer)

    def optimizer_pre_step_hook(self, optimizer, args, kwargs):
        grad_dict = self.optimizer_mon.fetch_grad(self, self.param2name)
        rows = []
        for name, tensor in grad_dict.items():
            stats = self._compute_stats(tensor)
            rows.append({"name": name, **stats})
        if rows:
            self.grad_context[optimizer]["rows"].extend(rows)

    def collect(self):
        rows = []
        for optimizer, ctx in self.grad_context.items():
            if ctx["rows"]:
                rows.extend(ctx["rows"])
                ctx["rows"] = []
        if not rows:
            return None
        slug = getattr(self, "slug", "weight_grad")
        step_provider = self._context.get("step_provider")
        step = step_provider() if callable(step_provider) else None
        rank = self._context.get("rank", None)
        return {
            "monitor": "weight_grad",
            "slug": slug,
            "rank": rank,
            "step": step,
            "rows": rows,
        }

    def stop(self):
        for opt_cls, original in self._patched_classes.items():
            try:
                opt_cls.step = original
            except Exception:
                pass
        self._patched_classes.clear()
        self.pre_step_hooks.clear()
        self.grad_context.clear()
