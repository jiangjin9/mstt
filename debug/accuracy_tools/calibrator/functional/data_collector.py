
import os
import torch
import zlib
import numpy as np
import inspect
import json
from pathlib import Path
from ..pytorch.module_processer import ModuleProcesser
# import ..dump.utils import DumpUtil
from .scope import BaseScope, RangeScope, build_scope
from .json_writer import DataWriter
from ..common.log import print_info_log, print_info_log_rank_0, print_error_log_rank_0
from ..common.utils import Const, get_rank_if_initialized
from ..common.file_check import FileOpen
from ..common.exceptions import CalibratorException
from .data_processor import build_data_processor


def build_collect_data(config):
    return DataCollector(config)
    # if config.task == "overflow_check":
    #     return OverflowCollector(config)
    # elif config.task == "summary":
    #     return SummaryCollector(config)
    # elif config.task == "md5":
    #     return MD5Collector(config)
    # elif config.task == "full":
    #     return FullCollector(config)


class DataCollector:
    tasks = ["overflow_check", "summary", "md5", "full"]
    tasks_need_tensor_data = ["overflow_check", "full"]

    def __init__(self, config):
        self.config = config
        self.data_writer = DataWriter()
        self.data_processor = build_data_processor(config.task, config.task_config, self.data_writer)
        self.module_count = {}
        self.scope = build_scope(RangeScope, self.config.scope, self.config.api_list)

    @property
    def dump_data_dir(self):
        return self.data_writer.dump_tensor_data_dir

    @property
    def dump_file_path(self):
        return self.data_writer.dump_file_path

    def write_json(self):
        self.data_writer.write_json()

    def __call__(self, name_template, module_type, module, pid, module_input_output):
        name = name_template
        if module_type == BaseScope.Module_Type_Module:
            try:  # ??todo why try except
                index = self.module_count_func(name, name_template)
            except IndexError as e:
                index = None
                pass
            name = name_template.format(index)
        if self.scope:
            self.scope.begin_module(name)
        if not self.scope or self.scope.check(name):
            print_info_log(f"Calibrator is collecting data on {name}.")
            if pid == os.getpid():
                # self.data_writer.process_dir(args, output)
                if "forward" in name:
                    data_info = self.data_processor.analyze_forward(name, module_input_output)
                    self.data_writer.update_stack(self.data_processor.analyze_api_call_stack(name))
                else:
                    data_info = self.data_processor.analyze_backward(name, module_input_output)
                self.data_writer.update_data(data_info)
                self.data_writer.update_construct({name: ModuleProcesser.api_parent_node})
                self.data_writer.update_construct(ModuleProcesser.module_node)
        if self.scope:
            self.scope.end_module(name)
        if hasattr(module, "input_args"):
            del module.input_args
        if hasattr(module, "input_kwargs"):
            del module.input_kwargs

    def module_count_func(self, name, name_template):
        module_name = name.split(".")[-3]
        if "forward" in name_template:
            if module_name not in self.module_count:
                self.module_count[module_name] = [0, [0]]
            else:
                if self.module_count[module_name][-1] and \
                        self.module_count[module_name][0] != self.module_count[module_name][-1][-1]:
                    self.module_count[module_name][-1].pop()
                self.module_count[module_name][0] += 1
                self.module_count[module_name][-1].append(self.module_count[module_name][0])
            index = self.module_count[module_name][0]
        else:
            backward_stack = self.module_count[module_name][-1] if module_name in self.module_count else []
            if not backward_stack:
                index = "abnormal"
            else:
                index = backward_stack.pop()
        return index

    def update_dump_paths(self, *args):
        self.data_writer.update_dump_paths(*args)
        self.data_writer.initialize_json_file(task=self.config.task, level=self.config.level)

    def generate_compare_script(self):
        template_path = os.path.join(os.path.dirname(__file__), '..', 'common', "compare_script.template")
        pkl_dir = os.path.dirname(self.dump_file_path)
        compare_script_path = os.path.join(pkl_dir, "compare_data.py")
        is_api_stack = "True" if self.config.task == Const.API_STACK else "False"

        try:
            with FileOpen(template_path, 'r') as ftemp, \
                    os.fdopen(os.open(compare_script_path, Const.WRITE_FLAGS, Const.WRITE_MODES), 'w+') as fout:
                code_temp = ftemp.read()
                fout.write(code_temp % (self.dump_file_path, self.dump_data_dir, is_api_stack))
        except OSError:
            print_error_log_rank_0(f"Failed to open file. Please check file {template_path} or path {pkl_dir}.")

        print_info_log_rank_0(f"Generate compare script successfully which is {compare_script_path}.")

