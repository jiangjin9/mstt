#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
# Copyright (C) 2024. Huawei Technologies Co., Ltd. All rights reserved.
# Licensed under the Apache License, Version 2.0 (the "License");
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
"""
import argparse
import json
import os
import math
import numpy as np
import torch
try:
    import torch_npu
except ImportError:
    pass

from api_accuracy_checker.compare.compare_utils import BinaryStandardApi, AbsoluteStandardApi, ULPStandardApi
from ptdbg_ascend.src.python.ptdbg_ascend.common.file_check_util import FileCheckConst, FileChecker, FileOpen
from msprobe.core.common.utils import check_file_or_directory_path
import re


TENSOR_DATA_LIST = ["torch.Tensor"]
TORCH_BOOL_TYPE = ["torch.bool"]
TORCH_INT_TYPE = ["torch.uint8", "torch.int8", "torch.int16", "torch.short", "torch.int32", "torch.int",
                  "torch.int64", "torch.long"]
TORCH_FLOAT_TYPE = ["torch.float16", "torch.half", "torch.bfloat16", "torch.float32", "torch.float",
                    "torch.float64", "torch.double"]
TORCH_COMPLEX_TYPE = ["torch.complex32", "torch.chalf", "torch.complex64", "torch.cfloat", "torch.complex128", "torch.cdouble"]


def check_json(json_path, propagation):
    check_file_or_directory_path(json_path)
    json_file = os.path.realpath(json_path)
    with FileOpen(json_file, 'r') as f:
        json_content = json.load(f)
    if not isinstance(json_content, dict):
        raise ValueError("content of json file is not a dictionary!")
    if len(list(json_content.items())) > 2:
        raise ValueError("json file has more than one API, only one API is allowed!")
    (api_full_name_forward, api_info_dict_forward) = list(json_content.items())[0]
    if propagation == 'backward':
        (api_full_name_backward, api_info_dict_backward) = list(json_content.items())[1]

    (api_type, api_name, ordinal_number, _) = api_full_name_forward.split(".", -1)
    if api_type not in ("Functional", "Tensor", "Torch"):
        raise ValueError("type {0} of API is not supported!".format(api_type))
    if propagation == 'backward':
        return (api_full_name_forward, api_info_dict_forward, api_full_name_backward, api_info_dict_backward)
    else:
        return (api_full_name_forward, api_info_dict_forward)


def check_user_settings(cmd_args):
    iter_t = cmd_args.iter_times
    if iter_t <= 0:
        raise ValueError("iter_times should be an integer bigger than zero!")
    # 通过 check_json 函数读取JSON文件并检查其内容是否合法。并根据传播方向返回相应的API信息
    if cmd_args.propagation == "backward":
        (api_full_name_forward, api_info_dict_forward, api_full_name_backward, api_info_dict_backward) = check_json(
            cmd_args.output_file, cmd_args.propagation)
        return api_full_name_forward, api_info_dict_forward, api_full_name_backward, api_info_dict_backward
    else:
        (api_full_name_forward, api_info_dict_forward) = check_json(cmd_args.output_file, cmd_args.propagation)
        return api_full_name_forward, api_info_dict_forward


def get_compare_standard(api_name):
    if api_name in BinaryStandardApi:
        return "CompareStandard.BINARY_EQUALITY_STANDARD"
    if api_name in AbsoluteStandardApi:
        return "CompareStandard.ABSOLUTE_THRESHOLD_STANDARD"
    if api_name in ULPStandardApi:
        return "CompareStandard.ULP_ERROR_STANDARD"
    return "CompareStandard.BENCHMARK_STANDARD"


def get_settings(cmd_args):
    '''
    internal_settings contain all information needed for the operator program.
    keys:
        api_full_name: api_type.api_name.ordinal_number
        api_type: type of API, one of torch.nn.functional, torch.Tensor or Torch
        api_name: name of API
        ordinal_number: how many times the same api has been called
        direction_status: forward
        random_seed: if mode is random_data, random seed is random_seed
        iter_times: if mode is random_data, generate iter_times group of data; if mode is real_data, iter_times does not matter
        args_element_assignment: code for args assignment
        args_list_generator_device: code for generate args list on device
        args_list_generator_bench: code for generate args list on bench
        kwargs_value_assignment: code for kwargs assignment
        kwargs_dict_generator_device: code for generate kwargs dict on device
        kwargs_dict_generator_bench: code for generate kwargs dict on bench
    '''
    if cmd_args.propagation == "backward":
        # 读取和检查json文件
        api_full_name_forward, api_info_dict_forward, api_full_name_backward, api_info_dict_backward = check_user_settings(cmd_args)
        args_info_forward = api_info_dict_forward.get("input_args")
        kwargs_info_forward = api_info_dict_forward.get("input_kwargs")
        args_info_backward = api_info_dict_backward.get("grad_input")
    else:
        # 读取和检查json文件
        api_full_name_forward, api_info_dict_forward = check_user_settings(cmd_args)
        args_info_forward = api_info_dict_forward.get("input_args")
        kwargs_info_forward = api_info_dict_forward.get("input_kwargs")

    # 根据用户设置生成内部设置字典，包含API名称、类型、比较标准、随机种子、迭代次数等信息
    internal_settings = {}
    internal_settings["propagation"] = cmd_args.propagation
    if cmd_args.propagation == "backward":
        internal_settings['api_full_name'] = api_full_name_backward
        (api_type, api_name, ordinal_number, _) = api_full_name_backward.split(".", -1)
    else:
        internal_settings["api_full_name"] = api_full_name_forward
        (api_type, api_name, ordinal_number, _) = api_full_name_forward.split(".", -1)
    if api_type == "Functional":
        internal_settings["api_type"] = "torch.nn.functional"
    elif api_type == "Tensor":
        internal_settings["api_type"] = "torch.Tensor"
    else:
        internal_settings["api_type"] = "torch"
    internal_settings["api_name"] = api_name
    internal_settings["compare_standard"] = get_compare_standard(api_name)
    internal_settings["ordinal_number"] = ordinal_number
    internal_settings["direction_status"] = cmd_args.propagation
    internal_settings["random_seed"] = cmd_args.random_seed
    if cmd_args.mode == "real_data":
        internal_settings["iter_times"] = 1
    else:
        internal_settings["iter_times"] = cmd_args.iter_times
    internal_settings["args_element_assignment"] = generate_args_element_assignment_code(args_info_forward)
    internal_settings["args_list_generator_device"] = generate_args_list_device(args_info_forward)
    internal_settings["args_list_generator_bench"] = generate_args_list_bench(args_info_forward)
    internal_settings["kwargs_value_assignment"] = generate_kwargs_value_assignment_code(kwargs_info_forward)
    internal_settings["kwargs_dict_generator_device"] = generate_kwargs_dict_device(kwargs_info_forward)
    internal_settings["kwargs_dict_generator_bench"] = generate_kwargs_dict_bench(kwargs_info_forward)
    if cmd_args.propagation == "backward":
        internal_settings["args_element_assignment_backward"] = generate_args_element_assignment_code(args_info_backward)
        internal_settings["args_list_generator_device_backward"] = generate_args_list_device(args_info_backward)
        internal_settings["args_list_generator_bench_backward"] = generate_args_list_bench(args_info_backward)
    else:
        internal_settings["args_element_assignment_backward"] = ''
        internal_settings["args_list_generator_device_backward"] = ''
        internal_settings["args_list_generator_bench_backward"] = ''

    return internal_settings


def recursive_args_element_assignment(args_info, name_number):
    args_element_assignment = ""
    for index, arg in enumerate(args_info):
        if isinstance(arg, (list, tuple)):
            new_args_element_assignment = recursive_args_element_assignment(arg, name_number + "_" + str(index))
            args_element_assignment += new_args_element_assignment
        else:
            arg["parameter_name"] = "arg" + name_number + "_" + str(index)
            args_element_assignment += "    " + "arg_info" + name_number + "_" + str(index) + " = " + "{}".format(str(arg)) + "\n"
            args_element_assignment += "    " + "arg" + name_number + "_" + str(index) + " = " + "generate_data(arg_info" + name_number + "_" + str(index) + ")" + "\n"
    return args_element_assignment


def generate_args_element_assignment_code(args_info):
    args_element_assignment = recursive_args_element_assignment(args_info, "")
    return args_element_assignment


def recursive_args_list(args_info, flag_device=False, flag_bench=False):
    args_list_generator = ""
    for index, arg in enumerate(args_info):
        if isinstance(arg, (list, tuple)):
            (left_bracket, right_bracket) = ("[", "]") if isinstance(arg, list) else ("(", ")")
            args_list_generator += left_bracket
            new_args_list_generator = recursive_args_list(arg, flag_device=flag_device, flag_bench=flag_bench)
            args_list_generator += new_args_list_generator
            args_list_generator += right_bracket
        else:
            args_list_generator += arg.get("parameter_name")
            if arg.get("type") in TENSOR_DATA_LIST:
                if flag_device:
                    args_list_generator += ".to(device)"
                if flag_bench:
                    args_list_generator += '.to(torch.device("cpu"))'
                    args_list_generator += ".to(RAISE_PRECISION.get(str(" + arg.get("parameter_name") + ".dtype), " + arg.get("parameter_name") + ".dtype))"
        args_list_generator += ", "
    return args_list_generator


def generate_args_list_device(args_info):
    args_list_generator_device = recursive_args_list(args_info, flag_device=True)
    return args_list_generator_device


def generate_args_list_bench(args_info):
    args_list_generator_bench = recursive_args_list(args_info, flag_bench=True)
    return args_list_generator_bench


def recursive_kwargs_value_assignment(info, key_name, name_number):
    kwargs_value_assignment = ""
    if isinstance(info, dict):
        if info.get("type") == "torch.device" or info.get("type") == "torch.dtype":
            kwargs_value_assignment += "    " + "kwarg_" + key_name + name_number + " = " + info.get("value")
        else:
            kwargs_value_assignment += "    " + "kwarg_info_" + key_name + name_number + " = " + "{}".format(str(info)) + "\n"
            kwargs_value_assignment += "    " + "kwarg_" + key_name + name_number + " = " + "generate_data(kwarg_info_" + key_name + name_number + ")" + "\n"
        info["parameter_name"] = "kwarg_" + key_name + name_number
    else:
        for index, arg in enumerate(info):
            new_kwargs_value_assignment = recursive_kwargs_value_assignment(arg, key_name, name_number + "_" + str(index))
            kwargs_value_assignment += new_kwargs_value_assignment
    return kwargs_value_assignment


def generate_kwargs_value_assignment_code(kwargs_info):
    kwargs_value_assignment = ""
    for key, value in kwargs_info.items():
        kwargs_value_assignment += recursive_kwargs_value_assignment(value, key, "")
    return kwargs_value_assignment


def recursive_kwargs_dict(info, flag_device=False, flag_bench=False):
    kwargs_dict_generator = ""
    if isinstance(info, dict):
        kwargs_dict_generator += info.get("parameter_name")
        if info.get("type") in TENSOR_DATA_LIST:
            if flag_device:
                kwargs_dict_generator += ".to(device)"
            if flag_bench:
                kwargs_dict_generator += '.to(torch.device("cpu"))'
                kwargs_dict_generator += ".to(RAISE_PRECISION.get(str(" + info.get("parameter_name") + ".dtype), " + info.get("parameter_name") + ".dtype))"
    else:
        (left_bracket, right_bracket) = ("[", "]") if isinstance(info, list) else ("(", ")")
        kwargs_dict_generator += left_bracket
        for arg in info:
            kwargs_dict_generator += recursive_kwargs_dict(arg, flag_device=flag_device, flag_bench=flag_bench)
            kwargs_dict_generator += ", "
        kwargs_dict_generator += right_bracket
    return kwargs_dict_generator


def generate_kwargs_dict_device(kwargs_info):
    kwargs_dict_generator_device = ""
    for key, value in kwargs_info.items():
        kwargs_dict_generator_device += '"' + key + '"' + ": "
        kwargs_dict_generator_device += recursive_kwargs_dict(value, flag_device=True) + ", "
    return kwargs_dict_generator_device


def generate_kwargs_dict_bench(kwargs_info):
    kwargs_dict_generator_bench = ""
    for key, value in kwargs_info.items():
        kwargs_dict_generator_bench += '"' + key + '"' + ": "
        kwargs_dict_generator_bench += recursive_kwargs_dict(value, flag_bench=True) + ", "
    return kwargs_dict_generator_bench

def update_data_name(data, dump_data_dir):
    if isinstance(data, list):
        for item in data:
            update_data_name(item, dump_data_dir)
    elif 'data_name' in data:
        data['data_name'] = dump_data_dir + data['data_name']

def load_real_data_path(value, dump_data_dir):
    if 'input_args' in value:
        for v in value['input_args']:
            update_data_name(v, dump_data_dir)
    if 'grad_input' in value:
        for v in value['grad_input']:
            if v is not None:
                update_data_name(v, dump_data_dir)
    for v in value['output']:
        update_data_name(v, dump_data_dir)
    return value

def extract_op(args):
    check_file_or_directory_path(args.dump_json_path)
    with FileOpen(args.dump_json_path, 'r') as file:
        data = json.load(file)
    extract_key_pattern = re.compile(f"^{re.escape(args.module_name)}\..+")
    new_data = {}
    for key, value in data['data'].items():
        if extract_key_pattern.match(key):
            if len(args.real_data_path) != 0:
                value = load_real_data_path(value, args.real_data_path)
            new_data[key] = value
    if not new_data:
        print(f"Error: The module '{args.module_name}' does not exist in the file.")
    else:
        with FileOpen(args.output_file, 'w') as file:
            json.dump(new_data, file, indent=4)
            print(f"The module '{args.module_name}' has been successfully extracted and saved in: {args.output_file}")

def op_generator_parser(parser):
    parser.add_argument("-dump", "--dump_json_path", dest="dump_json_path", default='', type=str,
                        help="<Required> Path of dump json file.",
                        required=False)
    parser.add_argument("-o", "--output_file", dest="output_file", type=str,
                        help="<Required> Path of API json file.",
                        required=True)
    parser.add_argument("-n", "--module_name", dest="module_name", type=str,
                        help="<Required> extract module name.",
                        required=True)
    parser.add_argument("-r", "--real_data_path", dest="real_data_path", default='', type=str,
                        help="<Required> Path of real data files.",
                        required=False)
    parser.add_argument("-p", "--propagation", dest="propagation", default='forward', type=str,
                        help="<Required> forward or backward.",
                        required=True)
    parser.add_argument("-m", "--mode", dest="mode", type=str, choices=("random_data", "real_data"),
                        help="<Required> Execute mode, should be random_data or real_data.",
                        required=True)
    parser.add_argument("-rs", "--random_seed", dest = "random_seed", type=int, default=1234,
                        help="<Optional> If mode is random_data, it is random seed.",
                        required=False)
    parser.add_argument("-it", "--iter_times", dest="iter_times", type=int, default=1,
                        help="<Optional> If mode is random_data, generate iter_times group of data.",
                        required=False)


def main():
    parser = argparse.ArgumentParser()
    op_generator_parser(parser)
    cmd_args = parser.parse_args()

    if len(cmd_args.dump_json_path) != 0:
        extract_op(cmd_args)
    internal_settings = get_settings(cmd_args)

    template_path = os.path.join(os.path.dirname(__file__), "operator_replication.template")
    operator_script_path = os.path.join(os.path.dirname(__file__), "{0}.py".format(internal_settings.get("api_full_name")))

    try:
        with FileOpen(template_path, 'r') as ftemp, FileOpen(operator_script_path, 'w') as fout:
            code_template = ftemp.read()
            fout.write(code_template.format(**internal_settings))
    except OSError:
        print(f"Failed to open file. Please check file {template_path} or {operator_script_path}.")

    print(f"Generate operator script successfully and the name is {operator_script_path}.")


if __name__ == "__main__":
    main()
