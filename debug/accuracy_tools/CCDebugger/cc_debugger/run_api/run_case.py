# !/usr/bin/python3.7
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Dict

import torch
from loguru import logger

import cc_debugger.common.utils as utils
from cc_debugger.core.enums import ModeType, InputKey


class RunCase:
    def __init__(self, api_name: str, data: dict, device):
        self.api_name = api_name
        self.args = data.get(InputKey.ARGS.value)
        self.kwargs = data.get(InputKey.KWARGS.value)
        self.device = device
        self.load_data_to_device()

    def load_data_to_device(self):
        self.args = utils.convert_tensor_to_device(self.args, self.device)
        self.kwargs = utils.convert_tensor_to_device(self.kwargs, self.device)

    def run_on_device(self):
        api = self.api_name
        if isinstance(api, str):
            api = eval(api)
        return api(*self.args, **self.kwargs)


class BackwardRunCase(RunCase):
    def __init__(self, api_name: str, data: Dict, device):
        super().__init__(api_name, data, device)
        self.grad_outputs = utils.convert_tensor_to_device(InputKey.GRAD.value, device)
        self.needs_input_grad = data.get(InputKey.NEED_GRAD.value)
        self.grad_inputs = []

    def set_tensors_required_grad(self, inputs):
        if isinstance(inputs, torch.Tensor) and "float" in str(inputs.dtype):
            inputs.requires_grad = True
            self.grad_inputs.append(inputs)
            return inputs
        if isinstance(inputs, dict):
            return {k: self.set_tensors_required_grad(v) for k, v in inputs.items()}
        if isinstance(inputs, (tuple, list)):
            return [self.set_tensors_required_grad(v) for v in inputs]
        return inputs

    def set_real_tensors_requires_grad(self):
        for i, v in enumerate(self.needs_input_grad):
            if v:
                self.args[i].requires_grad = True
                self.grad_inputs.append(self.args[i])
        return self.args

    def run_on_device(self):
        if self.grad_outputs:
            self.args = self.set_real_tensors_requires_grad()
        else:
            self.args = self.set_tensors_required_grad(self.args)
            self.kwargs = self.set_tensors_required_grad(self.kwargs)
        output_data = super().run_on_device()
        if self.grad_outputs is None:
            logger.info("no grad_outputs get, use torch ones_like to generate")
            self.grad_outputs = torch.ones_like(output_data.detach())
        # backward only once
        if "torch.return_types" in str(type(output_data)):
            output_data = output_data.values
        args_grad = torch.autograd.grad(output_data, self.grad_inputs, self.grad_outputs)
        return args_grad


class RunCaseFactory:
    run_test_map = {
        ModeType.BACKWARD.value: BackwardRunCase,
        ModeType.FORWARD.value: RunCase
    }

    @staticmethod
    def create_run_case(test_mode: ModeType = None):
        if not test_mode:
            test_mode = ModeType.FORWARD.value
        run_test_class = RunCaseFactory.run_test_map.get(test_mode)
        if run_test_class:
            return run_test_class
        else:
            raise ValueError(f"Invalid run test mode: {test_mode}")
