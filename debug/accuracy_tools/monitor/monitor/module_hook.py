import os
import uuid
import json
from collections import defaultdict
from functools import partial
from datetime import datetime
import torch

torch_version_above_or_equal_2 = torch.__version__.split('+')[0] >= '2.0'
if not torch_version_above_or_equal_2:
    raise ValueError("msmonitor require torch>=2.0")

import torch.distributed as dist
from torch import Stream
from torch.optim.optimizer import register_optimizer_step_pre_hook, register_optimizer_step_post_hook
from monitor.module_spec_verifier import validate_config_spec
from monitor.optimizer_collect import OptimizerMon, print_rank_0, OptimizerMonFactory
from monitor.features import eff_rank, get_sign_matches
from monitor.visualizer import HeatmapVisualizer
from monitor.anomaly_detect import AnomalyScanner, AnomalyDataFactory, SummaryWriterWithAD, CSVWriterWithAD, \
    BaseWriterWithAD
from monitor.anomaly_inform import AnomalyInformFactory
from monitor.anomaly_analyse import AnomalyDataWriter
from monitor.module_metric import get_metrics, write_metrics_tensorboard, write_metrics_csv, \
    get_summary_writer_tag_name, TensorMetrics, squash_param_name
from monitor.distributed.wrap_distributed import api_register, create_hooks, op_aggregate, get_process_group
from monitor.utils import print_warn_log, print_info_log, print_error_log, get_param_struct
from monitor.const import Const
from monitor.file_check import FileOpen

try:
    import torch_npu
except ImportError:
    pass


def param_is_not_tensor_parallel_duplicate(param, tp_group):
    return (hasattr(param, 'tensor_model_parallel') and param.tensor_model_parallel) or (
            torch.distributed.get_rank(group=tp_group) == 0
    )


def param_is_data_parallel_duplicate(dp_group):
    return torch.distributed.get_rank(group=dp_group) != 0


class ModuleHookContext:
    def __init__(self, module_name) -> None:
        self.step = 0
        self.micro_step = 0
        self.actv = []
        self.actvgrad = []
        self.module_name = module_name
        self.format_by_arg = {}
        self.verified = False
        self.focused_in_col = 0
        self.focused_out_col = 0
        self.ignore_in = False  # no need to care when no key 'input' or 'input_grad' found

    def set_format_by_arg(self, key_name: str, target_config: dict):
        if key_name in target_config[self.module_name]:
            self.format_by_arg[key_name] = target_config[self.module_name][key_name]
        elif key_name in ['input', 'input_grad']:
            self.ignore_in = True


class OptimizerContext:
    def __init__(self) -> None:
        self.step = 0
        self.param_effective_rank = defaultdict(float)
        self.param_mg_direction = defaultdict(float)
        self.param_adam_update = defaultdict()
        self.param_adam_ratio = defaultdict()
        self.param_weight_grad = defaultdict()
        self.param_exp_avg = defaultdict()
        self.param_exp_avg_sq = defaultdict()
        self.metric_list = []


class CommunicationContext:
    def __init__(self) -> None:
        self.data = {}

    @staticmethod
    def _agg(data):
        aggregated_data = {}
        for op, tag2tensorlist in data.items():
            aggregated_data[op] = {}
            for tag, tensorlist in tag2tensorlist.items():
                aggregated_data[op][tag] = op_aggregate(op, tensorlist)
        return aggregated_data

    def reset(self):
        self.data = {}

    def aggregate(self):
        self.data = self._agg(self.data)


class GradContext:
    def __init__(self) -> None:
        self.pre = []
        self.post = []
        self.acc_metric = []
        self.acc = {}
        self.actv = defaultdict(dict)

    def reset(self):
        self.pre.clear()
        self.post.clear()
        self.acc_metric.clear()
        self.acc.clear()
        self.actv.clear()


class TrainerMon:
    tensor_metrics = TensorMetrics()

    def __init__(self, config_file_path, process_group=None, params_have_main_grad=True, opt_ty=None) -> None:
        self.module_fwd_hook_context_by_module = defaultdict(ModuleHookContext)
        self.module_bwd_hook_context_by_module = defaultdict(ModuleHookContext)
        self.optimizer_context = defaultdict(OptimizerContext)
        self.cc_context = defaultdict(CommunicationContext)
        self.grad_context = GradContext()
        self.process_group = get_process_group(process_group)
        self.params_have_main_grad = params_have_main_grad
        with FileOpen(config_file_path, 'r') as f:
            self.config = json.load(f)
        self.module_rank_list = self.config.get("module_ranks", [])
        self.format = self.config.get('format', 'tensorboard')
        self.eps = self.config.get('eps', 1e-8)
        self.ops = self.config.get('ops', [])
        self.ndigits = self.config.get('ndigits', 6)
        self.xy_distribution = self.config.get('xy_distribution', False)
        if not self.xy_distribution:
            print_rank_0("> module input/output input_grad/output_grad is not monitored. ")
        # backward hook cause megatron-lm pipeline parallel schedule assert exception.
        # TBD: backward hook cause output tensor is view of some base tensor. root cause invesigation pending.
        self.forward_only = self.config.get('forward_only', False)
        if self.forward_only:
            print_rank_0("> only module forward is monitored. ")
        self.backward_only = self.config.get('backward_only', False)

        self.ur_distribution = self.config.get('ur_distribution', False)
        if not self.ur_distribution:
            print_rank_0("> update vector and ratio vector of adam is not monitored. ")
        self.mv_distribution = self.config.get("mv_distribution", False)
        if not self.mv_distribution:
            print_rank_0("> momentum and variance of adam is not monitored. ")
        self.wg_distribution = self.config.get("wg_distribution", False)
        if not self.wg_distribution:
            print_rank_0("> weight grad of specified module is not monitored. ")
        self.mg_direction = self.config.get('mg_direction', False)
        if not self.mg_direction:
            print_rank_0('> grad and momentum direction will not be compared.')
        self.cc_distribution = self.config.get("cc_distribution", {})
        if not self.cc_distribution.get('enable', False):
            print_rank_0("> cc operator is not monitored.")
            self.cc_log_only = False
        else:
            self.cc_codeline = self.cc_distribution.get('cc_codeline', [])
            self.cc_log_only = self.cc_distribution.get('cc_log_only', False)
            self.cc_logged_stack = defaultdict(set)
            self.cc_pre_hook = self.cc_distribution.get('cc_pre_hook', False)
            api_register.initialize_hook(*create_hooks(context=self.cc_context, monitor=self))
            api_register.redirect_api()

        alert_setting = self.config.get('alert', {"rules": []})
        self.alert_rules = AnomalyScanner.load_rules(alert_setting["rules"])
        anomaly_inform = AnomalyInformFactory.create_informer(
            **alert_setting["inform"]) if "inform" in alert_setting else None

        output_base_dir = os.getenv('MONITOR_OUTPUT_DIR', './monitor_output')
        cur_time = datetime.now().strftime('%b%d_%H-%M-%S')
        unique_id = str(uuid.uuid4())[:8]

        if dist.is_initialized():
            rank = dist.get_rank()
            tensorboard_dir = os.path.join(output_base_dir, f"{cur_time}-rank{rank}-{unique_id}")
            pp_stage = dist.get_group_rank(self.process_group, rank)
            group_mates = dist.get_process_group_ranks(self.process_group)
        else:
            rank = 0
            tensorboard_dir = os.path.join(output_base_dir, f"{cur_time}-{unique_id}")
            pp_stage = 0
            group_mates = [0]
        self.rank = rank

        # 初始化AnomalyData工厂
        self.anomaly_data_factory = AnomalyDataFactory(rank, pp_stage, group_mates) if alert_setting.get('dump',
                                                                                                         False) else None

        if self.format == 'tensorboard':
            writer = SummaryWriterWithAD
            self.write_metrics = write_metrics_tensorboard
        elif self.format == 'csv':
            writer = CSVWriterWithAD
            self.write_metrics = write_metrics_csv
        elif self.format == 'api':
            writer = BaseWriterWithAD
            self.write_metrics = write_metrics_tensorboard

        if (rank in self.module_rank_list) or len(self.module_rank_list) == 0:

            self.summary_writer = writer(
                tensorboard_dir,
                self.alert_rules,
                unique_id,
                anomaly_inform,
                self.anomaly_data_factory,
                self.ndigits
            )
            # 初始化anomaly deteted文件目录
            if self.anomaly_data_factory:
                self.anomaly_data_writer = AnomalyDataWriter(
                    os.path.join(output_base_dir, "anomaly_detected"), rank)
                self.anomaly_data_writer.init_detected_json()

        # A HeatmapVisualizer instance is associated with an image
        self.update_heatmap_visualizer = defaultdict(HeatmapVisualizer)
        self.ratio_heatmap_visualizer = defaultdict(HeatmapVisualizer)
        self.micro_batch_number = 1

        self.weight_hooked = False
        self.optimizer_hooked = False
        self.param_registered = False
        self.vpp = False
        self.dp_group = None
        self.tp_group = None

        self.param2name = defaultdict(str)
        self.param_name_call_id = {}
        self.call_id = 0

        self.mix_precision_optimizer_mon = OptimizerMonFactory.create_optimizer_mon(opt_ty)
        if opt_ty is None:
            if self.ur_distribution:
                raise Exception("ur_distribution cannot be enabled with unknown optimizer.")
            if self.mv_distribution:
                raise Exception("mv_distribution cannot be enabled with unknown optimizer.")
        self.verbose = False
        self.print_struct = self.config.get("print_struct", False)
        if self.print_struct:
            self.verbose = True
        self.struct_printed = False
        self.module_struct = defaultdict(dict)

        return

    def __del__(self):
        if hasattr(self, "summary_writer"):
            self.summary_writer.close()

    @staticmethod
    def set_wrapped_optimizer(_wrapped_optimizer):
        OptimizerMon.set_wrapped_optimizer(_wrapped_optimizer)

    @staticmethod
    def adhoc_check(target_tensor: torch.tensor, module_name: str, tensor_name: str, rank_list, ops_list):
        rank = None
        if dist.is_initialized():
            rank = dist.get_rank()
            if (rank not in rank_list) and len(rank_list) != 0:
                return
        TrainerMon.tensor_metrics.stat_insert(target_tensor, ops_list, module_name, tensor_name, rank)

    @staticmethod
    def build_tbtag_tensor_map(module_name, tag, tensor):
        metrics = {}
        rank = dist.get_rank() if dist.is_initialized() else None
        key = get_summary_writer_tag_name(module_name, tag, rank)
        if tensor is not None:
            metrics[key] = tensor
        return metrics

    @staticmethod
    def generate_cc_metrics(cc_name, cc_tensor):
        metrics = defaultdict(dict)
        rank = dist.get_rank() if dist.is_initialized() else None
        for op, tag2tensor in cc_tensor.data.items():
            for tag, tensor in tag2tensor.items():
                key = get_summary_writer_tag_name(cc_name, tag, rank)
                metrics[op].update({key: tensor})
        cc_tensor.reset()
        return metrics

    def hook_modules(self, model: torch.nn.Module, grad_acc_steps):
        if self.module_rank_list and (self.rank not in self.module_rank_list):
            return

        if not isinstance(model, list):
            model = [model]

        self._register_param_name(model)

        self.micro_batch_number = grad_acc_steps
        for vpp_stage, model_chunk in enumerate(model):
            vpp_stage = f'{vpp_stage}{Const.vpp_sep}' if self.vpp else ''
            targets = [x for x, _ in model_chunk.named_modules()] if self.print_struct else self.config[
                'targets'].keys()
            hooked_count = self._hook_module(targets, model_chunk, vpp_stage)
            print_rank_0(f"> {hooked_count} out of {len(self.config['targets'])} are monitored.")

        if not self.optimizer_hooked:
            self.hook_optimizer()
        return

    def generate_wgrad_metrics(self):
        if not self.wg_distribution:
            return {}, {}

        unreduced = {}
        if self.weight_hooked:
            for metric_name in self.ops:
                unreduced[metric_name] = get_metrics(metric_name, self.grad_context.acc, self.eps)
            self.grad_context.acc_metric = [unreduced]

        grad_dict = {}
        for param, name in self.param2name.items():
            if self.tp_group and not param_is_not_tensor_parallel_duplicate(param, self.tp_group):
                continue
            if self.dp_group and param_is_data_parallel_duplicate(self.dp_group):
                continue
            grad = param.main_grad if self.params_have_main_grad else param.grad
            if grad is None:
                print_warn_log(f"grad is None: {name}, maybe something wrong happened.")
                continue
            key = get_summary_writer_tag_name(name, 'post_grad', self.rank)
            grad_dict[key] = grad

        reduced = {op: get_metrics(op, grad_dict, self.eps) for op in self.ops}
        self.grad_context.post = [reduced]

        return reduced, unreduced

    def monitor_gnorm_with_ad(self, model, grad_acc_steps=1, optimizer=None, tp_group=None, dp_group=None):
        print_info_log(f'grad acc steps {grad_acc_steps}')
        self.hook_optimizer(optimizer)
        self.micro_batch_number = grad_acc_steps
        self.backward_only = True

        self.dp_group = dp_group
        self.tp_group = tp_group

        self._register_param_name(model)
        self._hook_weights()
        self.hook_modules(model, grad_acc_steps)

    def generate_param_metrics(self, tag, param_tensor):
        metrics = {}
        rank = dist.get_rank() if dist.is_initialized() else None
        for _, name in self.param2name.items():
            key = get_summary_writer_tag_name(name, tag, rank)
            if name not in param_tensor or param_tensor[name] is None:
                continue
            metrics[key] = param_tensor[name]
        return metrics

    def write_adhoc_check(self, step):
        TrainerMon.tensor_metrics.flush(self.summary_writer)

    def write_xy_tb(self, step):
        if not self.xy_distribution:
            return
        for _, fwd_context in self.module_fwd_hook_context_by_module.items():
            if len(fwd_context.actv) == 0:
                continue
            if not len(fwd_context.actv) == self.micro_batch_number:
                print_warn_log(
                    f"fwd_context.actv not equal to micro_batch_number: {len(fwd_context.actv)}, {self.micro_batch_number}")
            self.write_metrics(self.ops, self.summary_writer, fwd_context.actv, step, 'actv')
            fwd_context.actv.clear()

        self.write_metrics(self.ops, self.summary_writer, [self.grad_context.actv], step, 'grad_actv')

    def write_grad_tb(self, step):
        if not self.wg_distribution:
            return

        self.write_metrics(self.ops, self.summary_writer, self.grad_context.post, step, 'grad_reduced')
        self.write_metrics(self.ops, self.summary_writer, self.grad_context.acc_metric, step, 'grad_unreduced')

    def hook_optimizer(self, optimizer=None):
        # in DDP by default use params_have_main_grad
        def optimizer_pre_step_hook(optimizer, args, kwargs):
            context = self.optimizer_context[optimizer]
            if self.print_struct and not all(
                    value == {} for value in self.module_struct.values()) and not self.struct_printed:
                self._smallest_rank_print("> module struct:")
                self._smallest_rank_print(json.dumps(self.module_struct, indent=4))
                if not self.cc_log_only:
                    raise Exception("exit after first step when print model struct")
            if self.cc_log_only and context.step > 0:
                self._smallest_rank_print("> Used communication ops and corresponding stack")
                self._smallest_rank_print(
                    json.dumps({k: [i.split(';') for i in v] for k, v in self.cc_logged_stack.items()}, indent=4))
                raise Exception("exit after first step when print cc stack")

            self.generate_wgrad_metrics()

            mv_result = self.mix_precision_optimizer_mon.fetch_mv(self, optimizer, self.param2name)
            context.param_exp_avg = mv_result.exp_avg
            context.param_exp_avg_sq = mv_result.exp_avg_sq
            context.param_adam_update = mv_result.update
            context.param_adam_ratio = mv_result.ratio

            for param, name in self.param2name.items():
                if "params_effrank" in self.config and name in self.config["params_effrank"]:
                    context.param_effective_rank[name] = eff_rank(param.detach())
                grad = param.main_grad if self.params_have_main_grad else param.grad
                if grad is None:
                    print_warn_log(f"grad is None: {name}, maybe something wrong happened.")
                    continue

                if self.mg_direction:
                    if context.step == 0:
                        same_direction_ratio = torch.tensor(1.)
                    else:
                        same_direction_ratio = get_sign_matches(grad, context.param_exp_avg[name])
                    context.param_mg_direction[name] = same_direction_ratio

            tbtag_tensor_map = {}
            if self.mv_distribution:
                tbtag_tensor_map.update(self.generate_param_metrics('exp_avg', context.param_exp_avg))
                tbtag_tensor_map.update(self.generate_param_metrics('exp_avg_sq', context.param_exp_avg_sq))
            if self.mg_direction:
                tbtag_tensor_map.update(self.generate_param_metrics('mg_direction', context.param_mg_direction))
            metric_dict = {}
            for metric_name in self.ops:
                metric_dict[metric_name] = get_metrics(metric_name, tbtag_tensor_map, self.eps)
            for k, c in self.cc_context.items():
                c.aggregate()
                cc_metrics = self.generate_cc_metrics(k, c)
                for op, m in cc_metrics.items():
                    metric_dict[op].update(m)

            if not metric_dict:
                return
            context.metric_list.append(metric_dict)
            return

        def optimizer_post_step_hook(optimizer, args, kwargs):
            context = self.optimizer_context[optimizer]
            rank = dist.get_rank() if dist.is_initialized() else None

            if self.anomaly_data_factory:
                self.anomaly_data_factory.set_call_id(self.param_name_call_id)
            self.write_xy_tb(context.step)
            self.write_grad_tb(context.step)
            self.write_adhoc_check(context.step)

            if self.ur_distribution:
                for param_name, _ in context.param_adam_update.items():
                    self.update_heatmap_visualizer[param_name].visualize(
                        get_summary_writer_tag_name(param_name, 'adam_update', rank), context.step, self.summary_writer)
                for param_name, _ in context.param_adam_ratio.items():
                    self.ratio_heatmap_visualizer[param_name].visualize(
                        get_summary_writer_tag_name(param_name, 'adam_ratio', rank), context.step, self.summary_writer)

            if context.metric_list:
                self.write_metrics(self.ops, self.summary_writer, context.metric_list, context.step, 'other')
            context.metric_list.clear()
            context.step += 1
            self.grad_context.reset()
            if self.anomaly_data_factory:
                self.anomaly_data_writer.write_detected_json(self.summary_writer.get_anomalies())
            self.summary_writer.clear_anomalies()
            self.call_id = 0
            self.param_name_call_id.clear()
            return

        def patch_step(func, optimizer):
            def wrapper(*args, **kwargs):
                optimizer_pre_step_hook(optimizer, args, kwargs)
                out = func(*args, **kwargs)
                optimizer_post_step_hook(optimizer, args, kwargs)
                return out

            return wrapper

        if self.optimizer_hooked:
            return

        if optimizer:
            optimizer.__class__.step = patch_step(optimizer.__class__.step, optimizer)

        else:
            if not self.module_rank_list or (dist.is_initialized() and dist.get_rank() in self.module_rank_list):
                register_optimizer_step_pre_hook(optimizer_pre_step_hook)
                register_optimizer_step_post_hook(optimizer_post_step_hook)
        self.optimizer_hooked = True
        return

    def _smallest_rank_print(self, msg):
        if not self.verbose:
            return
        if dist.is_initialized():
            if self.module_rank_list:
                if dist.get_rank() == min(self.module_rank_list):
                    print_info_log(msg)
            else:
                if dist.get_rank() == 0:
                    print_info_log(msg)
        else:
            print_info_log(msg)

    def _register_param_name(self, model):
        if self.param_registered:
            return
        if not isinstance(model, list):
            model = [model]

        if len(model) > 1:
            self.vpp = True
            self._smallest_rank_print('vpp enabled')

        for vpp_stage, model_chunk in enumerate(model):
            prefix = f'{Const.vpp}{vpp_stage}{Const.vpp_sep}' if self.vpp else ''
            for param_name, param in model_chunk.named_parameters():
                name = prefix + squash_param_name(param_name)
                for target in self.config['targets'].keys():
                    if param_name.startswith(target) and param.requires_grad:
                        self._smallest_rank_print(f'>> monitoring: {name}')
                        setattr(param, "zero_out_wgrad", True)
                        if name in self.param2name.values() or name == '':
                            print_error_log(f'same name {name} for different param. Current param is {param_name}. \
                                            May be error of squash_param_name')
                            raise Exception("param with same name will be overwriten.")
                        self.param2name[param] = name
                        break

        self.param_registered = True

    def _hook_module(self, target_names, module: torch.nn.Module, vpp_stage=''):
        if '_modules' not in module.__dict__:
            # nothing to hook
            return 0

        def fwd_hook_fun(module, module_input, module_output):
            context: ModuleHookContext = self.module_fwd_hook_context_by_module[module]
            if self.print_struct:
                self.module_struct[context.module_name].update(
                    {"input": f"{get_param_struct(module_input)}", "output": f"{get_param_struct(module_output)}"})
                return
            if not context.format_by_arg:
                context.set_format_by_arg('input', self.config['targets'])
                context.set_format_by_arg('output', self.config['targets'])
            if not context.verified:
                if not context.ignore_in:
                    context.focused_in_col = validate_config_spec(context.format_by_arg['input'], module_input,
                                                                  context.module_name, 'input')
                context.focused_out_col = validate_config_spec(context.format_by_arg['output'], module_output,
                                                               context.module_name, 'output')
                context.verified = True
            # expect output be tensor type
            tbtag_tensor_map = {}
            if not context.ignore_in:
                cared_input = module_input if context.focused_in_col is None else module_input[context.focused_in_col]
                tbtag_tensor_map.update(self.build_tbtag_tensor_map(context.module_name, 'input', cared_input))
            cared_output = module_output if context.focused_out_col is None else module_output[context.focused_out_col]
            tbtag_tensor_map.update(self.build_tbtag_tensor_map(context.module_name, 'output', cared_output))
            metric_dict = {}
            for metric_name in self.ops:
                metric_dict[metric_name] = get_metrics(metric_name, tbtag_tensor_map, self.eps)
            if context.micro_step == 0 and context.actv:
                print_warn_log(
                    f"actv context of {context.module_name} is not empty when first micro_step, maybe something wrong happened. Now clear it.")
                context.actv.clear()
            context.actv.append(metric_dict)

            context.micro_step += 1
            if context.micro_step == self.micro_batch_number:
                context.micro_step = 0
                context.step += 1
            return

        def bwd_hook_fun(module, input_grad, output_grad):
            context: ModuleHookContext = self.module_bwd_hook_context_by_module[module]
            if self.print_struct:
                self.module_struct[context.module_name].update(
                    {"input_grad": f"{get_param_struct(input_grad)}",
                     "output_grad": f"{get_param_struct(output_grad)}"})
                return
            if not context.format_by_arg:
                context.set_format_by_arg('input_grad', self.config['targets'])
                context.set_format_by_arg('output_grad', self.config['targets'])
            if not context.format_by_arg:
                return
            if not context.verified:
                if not context.ignore_in:
                    context.focused_in_col = validate_config_spec(context.format_by_arg['input_grad'], input_grad,
                                                                  context.module_name, 'input_grad')
                context.focused_out_col = validate_config_spec(context.format_by_arg['output_grad'], output_grad,
                                                               context.module_name, 'output_grad')
                context.verified = True

            tbtag_tensor_map = {}
            if not context.ignore_in:
                cared_input_grad = input_grad if context.focused_in_col is None else input_grad[context.focused_in_col]
                tbtag_tensor_map.update(
                    self.build_tbtag_tensor_map(context.module_name + f'_{context.micro_step}', f'input_grad',
                                                cared_input_grad))
            cared_output_grad = output_grad if context.focused_out_col is None else output_grad[context.focused_out_col]
            tbtag_tensor_map.update(
                self.build_tbtag_tensor_map(context.module_name + f'_{context.micro_step}', f'output_grad',
                                            cared_output_grad))

            if context.micro_step == 0 and context.actvgrad:
                print_warn_log(
                    f"actvgrad context of {context.module_name} is not empty when first micro_step, maybe something wrong happened. Now clear it.")
                context.actvgrad.clear()

            for metric_name in self.ops:
                self.grad_context.actv[metric_name].update(get_metrics(metric_name, tbtag_tensor_map, self.eps))

            context.micro_step += 1
            if context.micro_step == self.micro_batch_number:
                context.micro_step = 0
                context.step += 1
            return

        if self.backward_only and self.forward_only:
            print_warn_log('not enable backward_only and forward_only simultaneously')

        hooked_count = 0
        if self.xy_distribution or self.print_struct:
            for module_name, submodule in module.named_modules():
                name = vpp_stage + module_name
                self.module_struct[name] = {}
                if name in target_names or module_name in target_names:
                    if not self.backward_only:
                        submodule.register_forward_hook(fwd_hook_fun)
                        self.module_fwd_hook_context_by_module[submodule] = ModuleHookContext(name)
                    if not self.forward_only:
                        submodule.register_full_backward_hook(bwd_hook_fun)
                        self.module_bwd_hook_context_by_module[submodule] = ModuleHookContext(name)
                    print_rank_0(f"> {name} is monitored successfully")
                    hooked_count += 1
        return hooked_count

    def _hook_weights(self):
        context = self.grad_context

        @torch.no_grad
        def param_hook(*args, context_dict, param, key, name):
            param.micro_step += 1
            self.param_name_call_id[name] = self.call_id
            self.call_id += 1
            if param.micro_step == self.micro_batch_number:
                param.micro_step = 0
                if self.params_have_main_grad:
                    context_dict[key] = param.main_grad.clone()
                else:
                    context_dict[key] = param.grad.clone()

        for param, name in self.param2name.items():
            key = get_summary_writer_tag_name(name, 'acc_grad', self.rank)
            setattr(param, 'micro_step', 0)
            param_tmp = param.expand_as(param)
            grad_acc = param_tmp.grad_fn.next_functions[0][0]
            grad_acc.register_hook(partial(param_hook, context_dict=context.acc, param=param, key=key, name=name))

        self.weight_hooked = True
