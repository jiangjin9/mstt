import math
import re
import statistics
import itertools
from collections import defaultdict

import torch

from kj600.const import Const
from kj600.features import square_sum, get_max, get_min, get_zeros, get_nans, get_norm, get_mean
from kj600.utils import print_warn_log


def get_summary_writer_tag_name(module_or_param_name:str, tag:str, rank):
    if rank is None:
        return f"{module_or_param_name}/{tag}"
    else:
        return f"{module_or_param_name}/rank{rank}/{tag}"

def squash_param_name(param_name):
    name = ''
    for pattern in ['layers?\.(.*)', 'embeddings?\.(.*)', 'final.*', 'output.*','norm.*']:
        match = re.findall(pattern, param_name)
        if match:
            name += match[0]
            break
    if name == '':
        name = param_name
    return name

# 用于存储所有metric实现类的注册表
config_metric_registry = {}


def register_config_metric(key, cls=None):
    """装饰器 用于注册Metric的实现类"""
    if cls is None:
        # 无参数时，返回装饰器函数
        return lambda cls: register_config_metric(key, cls)
    config_metric_registry[key] = cls
    return cls

class TensorMetrics:
    def __init__(self) -> None:
        self.metrics = {} #tensor_tag --> []
        self.cur_idx = {}

    fun_map = {"norm": get_norm, "max": get_max, "min": get_min, "mean": get_mean}
    #get stats and insert into metrics dictionary
    def stat_insert(self, tensor, stat_ops, module_name, tensor_name, rank, eps=1e-8):
        prefix = get_summary_writer_tag_name(module_name, tensor_name, rank)
        for stat_op in stat_ops:
            y = TensorMetrics.fun_map[stat_op](tensor)
            key = f"{prefix}_{stat_op}"
            if key not in self.metrics:
                self.metrics[key] = []
                self.cur_idx[key] = 0
            self.metrics[key].append(y)

    def flush(self, tb_writer):
        for key, metric_list in self.metrics.items():
            start = self.cur_idx[key]
            for v in metric_list[start:]:
                tb_writer.add_scalar(key, v.item(), global_step=self.cur_idx[key])
                self.cur_idx[key] += 1

class Metric(object):
    @staticmethod
    def get_metric_value(tensor, eps, dim):
        raise NotImplemented

    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, step):
        pass

    def get_metrics(self, tag2tensor: dict, eps):
        metrics_dict = {}
        indices2tag = {}
        number2tensorlist = defaultdict(list)
        # stack the tensor which has the same number elements
        for index, (tag, tensor) in enumerate(tag2tensor.items()):
            elements_number = tensor.numel()
            indices2tag[(elements_number, len(number2tensorlist[elements_number]))] = tag
            number2tensorlist[elements_number].append(tensor.view(-1))
        for number, tensor_list in number2tensorlist.items():
            stacked_tensor = torch.stack(tensor_list, dim=0)
            metric_values = self.get_metric_value(stacked_tensor, eps, dim=-1)
            for index, metric_value in enumerate(metric_values):
                tag = indices2tag[(number, index)]
                metrics_dict[tag] = metric_value
                if torch.isnan(metric_value):
                    print_warn_log(f'nan when calculate metric for {tag}')
        del indices2tag
        del number2tensorlist
        return metrics_dict

@register_config_metric("min")
class MinMetric(Metric):
    @staticmethod
    def get_metric_value(tensor, eps, dim):
        return get_min(tensor, dim)

    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, step):
        for key in metric_value[0][metric_name].keys():
            min_value = min([item[metric_name][key].item() for item in metric_value])
            summary_writer.add_scalar(f'{key}_min', min_value, step)


@register_config_metric("mean")
class MeanMetric(Metric):
    @staticmethod
    def get_metric_value(tensor, eps, dim):
        return get_mean(tensor, dim)

    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, step):
        for key in metric_value[0][metric_name].keys():
            mean_value = sum([item[metric_name][key].item() for item in metric_value]) / len(metric_value)
            summary_writer.add_scalar(f'{key}_mean', mean_value, step)


@register_config_metric("max")
class MaxMetric(Metric):
    @staticmethod
    def get_metric_value(tensor, eps, dim):
        return get_max(tensor, dim)

    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, step):
        for key in metric_value[0][metric_name].keys():
            max_value = max([item[metric_name][key].item() for item in metric_value])
            summary_writer.add_scalar(f'{key}_max', max_value, step)


@register_config_metric("norm")
class NormMetric(Metric):
    @staticmethod
    def get_metric_value(tensor, eps, dim):
        return square_sum(tensor, dim)

    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, step):
        for key in metric_value[0][metric_name].keys():
            norm_value = math.sqrt(sum([item[metric_name][key].item() for item in metric_value]))
            summary_writer.add_scalar(f'{key}_norm', norm_value, step)

@register_config_metric("zeros")
class ZerosMetric(Metric):
    @staticmethod
    def get_metric_value(tensor, eps, dim):
        return get_zeros(tensor, eps, dim)

    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, step):
        for key in metric_value[0][metric_name].keys():
            zeros_value = statistics.mean([item[metric_name][key].item() for item in metric_value])
            summary_writer.add_scalar(f'{key}_zeros', zeros_value, step)

@register_config_metric("nans")
class NaNsMetric(Metric):
    @staticmethod
    def get_metric_value(t, eps, dim):
        return get_nans(t, dim)
    
    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, step):
        for key in metric_value[0][metric_name].keys():
            nans_value = sum([v[metric_name][key].item() for v in metric_value])
            summary_writer.add_scalar(f'{key}_nans', nans_value, step)

@register_config_metric("id")
class IdentMetric(Metric):
    @staticmethod
    def get_metric_value(tensor, eps, dim):
        if tensor.dim() != 0:
            return None
        return tensor

    @staticmethod
    def metric_tensorboard(metric_name, summary_writer, metric_value, context): #metric_value is a dict, key is parameter name and value is a list of scalar tensor
        if len(metric_value) == 1:
            for key, value in metric_value[0][metric_name].items():
                if not value:
                    continue
                summary_writer.add_scalar(f'{key}_identical', value.item(), context)

def reorder_metric(metrics):
    new_metrics = {}
    for op, tag2metric in metrics.items():
        for tag, metric in tag2metric.items():
            if tag not in new_metrics:
                new_metrics[tag] = {}
            new_metrics[tag][op] = metric
    return new_metrics
    
def sqrt_norm_metric(metrics):
    if 'norm' in metrics:
        metrics["norm"] = {tag:metric**0.5 for tag, metric in metrics["norm"].items()}

def get_metrics(metric_name, tag2tensor, eps):
    try:
        fun_metric = config_metric_registry[metric_name]
        return fun_metric().get_metrics(tag2tensor, eps)
    except KeyError as e:
        raise ValueError(f"Not supported this metric, expected metric: {config_metric_registry.keys()}, actual metric: {metric_name}") from e
    
def write_metrics_tensorboard(ops, summary_writer, metric_value, step, prefix=''):
    for metric_name in ops:
        try:
            fun_metric = config_metric_registry[metric_name]
            fun_metric.metric_tensorboard(metric_name, summary_writer, metric_value, step)
        except KeyError as e:
            raise ValueError(f"Not supported this metric, expected metric: {config_metric_registry.keys()}, actual metric: {metric_name}") from e

def write_metrics_csv(ops, summary_writer, metric_value, step, prefix=''):
    for metric_name in ops:
        try:
            fun_metric = config_metric_registry[metric_name]
            fun_metric.metric_tensorboard(metric_name, summary_writer, metric_value, step)
            
        except KeyError as e:
            raise ValueError(f"Not supported this metric, expected metric: {config_metric_registry.keys()}, actual metric: {metric_name}") from e
    
    if not summary_writer.header:
        if prefix == 'actv':
            summary_writer.header = ['module_name']
        else:
            summary_writer.header = ['param_name']

        if prefix in ['actv', 'actv_grad']:
            summary_writer.header.extend([''.join(i) for i in itertools.product(ops, ['_input', '_output'])])
        else:
            summary_writer.header.extend(ops)

        for key in metric_value[0][ops[0]].keys():
            if Const.VPP_SEP in key:
                summary_writer.header.insert(0, 'vpp_stage')
            break
    summary_writer.write_csv(prefix, step)
    summary_writer.header = []
