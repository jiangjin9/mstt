#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
"""
枚举类

"""
from enum import Enum


class TensorFloatType(Enum):
    B_FLOAT_16 = 'bfloat16'
    FLOAT_16 = 'float16'
    FLOAT_32 = 'float32'
    FLOAT_64 = 'float64'


class PerturbationModeType(Enum):
    """
    扰动方式类型

    """
    ADD_NOISE = 'add_noise'
    CHANGE_VALUE = 'change_value'
    IMPROVE_PRECISION = 'improve_precision'
    NO_CHANGE = "no_change"


class NormType(Enum):
    """
    范数类型
    """
    ONE_NORM = (1, 'one_norm')
    TWO_NORM = (2, 'two_norm')
    ENDLESS_NORM = (3, 'endless_norm')


class HandlerType(Enum):
    """
    Handler的类型定义

    """
    CHECK = 'check'
    FIX = 'fix'
    PREHEAT = "preheat"
    PFIX = 'pfix'
    RELATIVE = 'relative'


class FuzzThreshold(Enum):
    """
    扰动阈值定义
    """
    BF16_THD = 1e-4
    F16_THD = 1e-6
    F32_THD = 1e-8
    F64_THD = 1e-16


class ModeType(Enum):
    """
    fuzz扰动模式(forward、backward)
    """
    FORWARD = 'forward'
    BACKWARD = 'backward'


class CCDMode(Enum):
    """
    工具比对模式
    """
    CPU = 'cpu'
    NPU = 'npu'
    GPU = 'gpu'


class PostResField(Enum):
    ERROR = "error"
    RESULT = "result"


class InputKey(Enum):
    ARGS = "call_param_args"
    KWARGS = "call_param_kwargs"
    CLA = "init_class"
    GRAD = "grad_outputs"
    NEED_GRAD = "needs_input_grad"
    OUTPUT = "output"


class Apis(Enum):
    API_RUN_COMPARE = "run-api-compare"
    API_AUTOGRAD = "api-autograd"
    API_RESULT = "run-api-result"
    MODEL_RESULT = "run-model-result"
    API_SINGLE_COMPARE = "single_compare"
    SINGLE_PERF = "single_perf"
