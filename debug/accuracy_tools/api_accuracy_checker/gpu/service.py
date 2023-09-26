# !/usr/bin/env python3
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2023. All rights reserved.

import pickle

import torch
from pathlib import Path

import api_accuracy_checker.common.utils as utils
from api_accuracy_checker.run_ut.run_ut import exec_api, generate_device_params


def accept_store_temp(temp_dir, file_list):
    file_path_list = []
    for index, file in enumerate(file_list):
        _file = Path(temp_dir).joinpath(f"{index}_{file.filename}").resolve()
        with open(_file, 'wb') as fw:
            fw.write(file.file.read())
        file_path_list.append(_file)
    return file_path_list


def load_and_run_api(input_file, device):
    data = utils.load_file(input_file)
    gpu_args, gpu_kwargs = generate_device_params(data['args'], data['kwargs'], True, device)
    gpu_grad, _ = generate_device_params(data['grad'], {}, False, device)
    out, grad_out = run_gpu(data['api_type'], data['api_name'], gpu_args, gpu_kwargs, gpu_grad, data['grad_index'])
    res = {'out': out, 'grad_out': grad_out}
    return pickle.dumps(res, protocol=4)


def run_gpu(api_type, api_name, gpu_args, gpu_kwargs, grad, grad_index):
    out = exec_api(api_type, api_name, gpu_args, gpu_kwargs)
    grad_out = None
    if grad is not None:
        grad_out = run_backward_gpu(gpu_args, grad, grad_index, out)
    return out, grad_out


def run_backward_gpu(args, grad, grad_index, out):
    if grad_index is not None:
        out[grad_index].backward(grad)
    elif isinstance(out, (list, tuple)):
        raise NotImplementedError("Multiple backward is not supported.")
    else:
        out.backward(grad)
    args_grad = []
    for arg in args:
        if isinstance(arg, torch.Tensor):
            args_grad.append(arg.grad)
    grad_out = args_grad
    return grad_out
