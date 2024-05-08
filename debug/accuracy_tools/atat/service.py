import os
import functools
import torch
from .functional import build_repair, build_collect_data, build_step_post_process


class Service():
    def __init__(self, config):
        self.config = config
        self.repair = build_repair(config)
        self.collect_data = build_collect_data(config)
        self.step_post_process = build_step_post_process(config)
        self.switch = False

    def build_hook(self, name, module_type):
        pid = os.getpid()

        def pre_hook(repair, module, args, kwargs):
            if repair:
                args, kwargs = repair.convert(name, module_type, args, kwargs)
            return args, kwargs

        def hook(repair, module, in_feat, out_feat):
            nonlocal name, module_type, pid
            if not self.switch:
                return
            if self.collect_data:
                self.collect_data(name, module_type, pid, in_feat, out_feat)
            if repair:
                out_feat = repair.invert(name, module_type, out_feat)

            return out_feat

        pre_forward_hook = functools.partial(hook, self.repair)
        forward_hook = functools.partial(hook, self.repair)
        backward_hook = functools.partial(hook, None)
        return pre_forward_hook, forward_hook, backward_hook

    def step(self):
        if self.step_post_process:
            self.step_post_process()
            