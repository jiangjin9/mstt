import torch
from abc import ABC, abstractmethod
from collections import defaultdict, namedtuple

from .base_monitor import BaseMonitor

MvResult = namedtuple('MvResult', ['exp_avg', 'exp_avg_sq', 'update', 'ratio'])


class OptimizerMon(ABC):
    def __init__(self, optimizer):
        self.optimizer = optimizer

    @abstractmethod
    def fetch_grad(self, param_groups, param2name):
        pass

    @abstractmethod
    def fetch_mv(self, param_groups, param2name):
        pass

    def patch_grad_sync(self, monitor):
        pass

    def restore_grad_sync(self, monitor):
        pass


class GeneralOptimizerMon(OptimizerMon):
    def fetch_grad(self, monitor, param2name):
        grad_dict = {}
        for param, name in param2name.items():
            if monitor.params_have_main_grad:
                grad = param.main_grad
            else:
                grad = param.grad
            if grad is None:
                continue
            grad_dict[name] = grad
        return grad_dict

    def fetch_mv(self, monitor, param2name):
        exp_avg_dict = {}
        exp_avg_sq_dict = {}
        for param, name in param2name.items():
            state = self.optimizer.state[param]
            if 'exp_avg' in state:
                exp_avg_dict[name] = state['exp_avg']
            if 'exp_avg_sq' in state:
                exp_avg_sq_dict[name] = state['exp_avg_sq']
        return MvResult(exp_avg=exp_avg_dict, exp_avg_sq=exp_avg_sq_dict, update=None, ratio=None)


class PyTorchOptimizerMonitor(BaseMonitor):
    def __init__(self):
        super().__init__()
        self.optimizer_mon = None
        self.optimizer_context = defaultdict(lambda: type('obj', (object,), {'step': 0, 'metric_dict': {}}))
        self.param2name = {}
        self.name2param = {}
        self.pre_step_hooks = []
        self.post_step_hooks = []
        self.params_have_main_grad = False

    def set_config(self, config):
        normalized_config = config.get("optimizer", config) if isinstance(config, dict) else config
        super().set_config(normalized_config)
        if isinstance(normalized_config, dict):
            self.params_have_main_grad = bool(normalized_config.get("params_have_main_grad", False))

    def start(self, model=None, optimizer=None, **context):
        self.set_context(model=model, optimizer=optimizer, **context)
        model = model or self._context.get("model")
        optimizer = optimizer or self._context.get("optimizer")
        if model is None or optimizer is None:
            raise ValueError("Model and optimizer must be provided to start PyTorchOptimizerMonitor")
        self.optimizer_mon = OptimizerMonFactory.create_optimizer_mon(optimizer)
        self._register_param_name(model)
        self.hook_optimizer(optimizer)

    def stop(self):
        # Logic to remove hooks
        pass

    def collect(self):
        # Logic to collect and return data
        return {}

    def _register_param_name(self, model):
        for name, param in model.named_parameters():
            self.param2name[param] = name
            self.name2param[name] = param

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

        optimizer.__class__.step = patch_step(optimizer.__class__.step, optimizer)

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
            # This should be adapted to how you store metrics
            for metric_type, metric_values in context.metric_dict.items():
                for name, value in metric_values.items():
                    data.append({
                        'monitor': 'optimizer',
                        'name': name,
                        'op': metric_type,
                        'value': value.item() if torch.is_tensor(value) else value
                    })
            context.metric_dict.clear()
        return data

    def _get_metrics(self, ops, tag_tensor_map, eps, target_dict):
        for op in ops:
            for tag, tensor in tag_tensor_map.items():
                if op == 'mean':
                    target_dict.setdefault(op, {})[tag] = tensor.mean().item()
                # Add other ops as needed

    def generate_wgrad_metrics(self, grad_dict, context):
        if not self.config.get('wg_distribution', False):
            return
        context.metric_dict.setdefault('grad', {})
        self._get_metrics(self.config.get('ops', []), grad_dict, self.config.get('eps', 1e-8), context.metric_dict['grad'])

    def generate_mv_metrics(self, context):
        if not self.config.get('mv_distribution', False):
            return
        context.metric_dict.setdefault('exp_avg', {})
        context.metric_dict.setdefault('exp_avg_sq', {})
        self._get_metrics(self.config.get('ops', []), context.param_exp_avg, self.config.get('eps', 1e-8), context.metric_dict['exp_avg'])
        self._get_metrics(self.config.get('ops', []), context.param_exp_avg_sq, self.config.get('eps', 1e-8), context.metric_dict['exp_avg_sq'])

    def generate_param_metrics(self, context, stage):
        if not self.config.get('param_distribution', False):
            return
        param_dict = {name: param.data for name, param in self.name2param.items()}
        metric_key = f'param_{stage}'
        context.metric_dict.setdefault(metric_key, {})
        self._get_metrics(self.config.get('ops', []), param_dict, self.config.get('eps', 1e-8), context.metric_dict[metric_key])


class OptimizerMonFactory:
    @staticmethod
    def create_optimizer_mon(optimizer):
        # Add logic to detect optimizer type (e.g., Megatron, DeepSpeed)
        # For now, default to GeneralOptimizerMon
        return GeneralOptimizerMon(optimizer)
