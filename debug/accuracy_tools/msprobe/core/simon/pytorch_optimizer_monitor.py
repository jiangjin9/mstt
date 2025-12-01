import torch
from collections import defaultdict

from msprobe.core.simon.optimizer_monitor import OptimizerMonitor
from msprobe.core.simon.pytorch_optimizer_backend import OptimizerMonFactory


class PyTorchOptimizerMonitor(OptimizerMonitor):
    def __init__(self):
        super().__init__()
        self.optimizer_context = defaultdict(lambda: type('obj', (object,), {'step': 0, 'metric_dict': {}}))
        self.pre_step_hooks = []
        self.post_step_hooks = []
        self._patched_classes = {}
        self.tp_group = None

    def build_backend(self, optimizer):
        return OptimizerMonFactory.create_optimizer_mon(optimizer)

    def start(self, model=None, optimizer=None, **context):
        self.set_context(model=model, optimizer=optimizer, **context)
        self.tp_group = self._context.get("tp_group")
        model = model or self._context.get("model")
        optimizer = optimizer or self._context.get("optimizer")
        if model is None or optimizer is None:
            raise ValueError("Model and optimizer must be provided to start PyTorchOptimizerMonitor")
        self.optimizer_mon = self.build_backend(optimizer)
        self._register_param_name(model)
        self.hook_optimizer(optimizer)

    def hook_optimizer(self, optimizer):
        self.pre_step_hooks.append(self.optimizer_pre_step_hook)
        self.post_step_hooks.append(self.optimizer_post_step_hook)

        def patch_step(func, optimizer):
            def wrapper(*args, **kwargs):
                for hook in self.pre_step_hooks:
                    hook(optimizer, args, kwargs)
                out = func(*args, **kwargs)
                for hook in self.post_step_hooks:
                    hook(optimizer, args, kwargs)
                return out
            return wrapper

        opt_cls = optimizer.__class__
        if opt_cls not in self._patched_classes:
            self._patched_classes[opt_cls] = opt_cls.step
            opt_cls.step = patch_step(opt_cls.step, optimizer)

    def optimizer_pre_step_hook(self, optimizer, args, kwargs):
        context = self.optimizer_context[optimizer]
        grad_dict = self.optimizer_mon.fetch_grad(self, self.param2name)
        mv_result = self.optimizer_mon.fetch_mv(self, self.param2name)
        if mv_result:
            context.param_exp_avg = mv_result.exp_avg
            context.param_exp_avg_sq = mv_result.exp_avg_sq

        self.generate_wgrad_metrics(grad_dict, context)
        self.generate_mv_metrics(context)
        self.generate_param_metrics(context, 'pre')
        context.step += 1

    def optimizer_post_step_hook(self, optimizer, args, kwargs):
        context = self.optimizer_context[optimizer]
        self.generate_param_metrics(context, 'post')

    def collect(self):
        data = []
        for optimizer, context in self.optimizer_context.items():
            # context.metric_dict 结构：
            # {
            #   "grad": {"min": {param_name: val, ...}, "max": {...}, ...},
            #   "exp_avg": {...},
            #   "param_pre": {...},
            #   ...
            # }
            for metric_group, metric_values in context.metric_dict.items():
                for op_name, name2value in metric_values.items():
                    for name, value in name2value.items():
                        scalar = value.item() if torch.is_tensor(value) else value
                        data.append({
                            'monitor': 'optimizer',
                            'name': name,
                            'op': f"{metric_group}.{op_name}",
                            'value': scalar
                        })
            context.metric_dict.clear()
        if not data:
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
            "rows": data,
        }

    def stop(self):
        for opt_cls, original in self._patched_classes.items():
            try:
                opt_cls.step = original
            except Exception:
                pass
        self._patched_classes.clear()
        self.pre_step_hooks.clear()
        self.post_step_hooks.clear()
        self.optimizer_context.clear()

    def _get_metrics(self, tag_tensor_map, target_dict):
        for tag, tensor in tag_tensor_map.items():
            if tensor is None:
                continue
            stats = self._compute_stats(tensor)
            for op_name, value in stats.items():
                target_dict.setdefault(op_name, {})[tag] = value

    def generate_wgrad_metrics(self, grad_dict, context):
        if not self.config.get('wg_distribution', False):
            return
        context.metric_dict.setdefault('grad', {})
        self._get_metrics(grad_dict, context.metric_dict['grad'])

    def generate_mv_metrics(self, context):
        if not self.config.get('mv_distribution', False):
            return
        context.metric_dict.setdefault('exp_avg', {})
        context.metric_dict.setdefault('exp_avg_sq', {})
        self._get_metrics(context.param_exp_avg, context.metric_dict['exp_avg'])
        self._get_metrics(context.param_exp_avg_sq, context.metric_dict['exp_avg_sq'])

    def generate_param_metrics(self, context, stage):
        if not self.config.get('param_distribution', False):
            return
        param_dict = {name: param.data for name, param in self.name2param.items()}
        metric_key = f'param_{stage}'
        context.metric_dict.setdefault(metric_key, {})
        self._get_metrics(param_dict, context.metric_dict[metric_key])
