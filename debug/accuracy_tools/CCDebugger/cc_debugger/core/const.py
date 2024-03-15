#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
"""
常量类

"""
import os
import stat
from typing import Dict
import torch
from cc_debugger.core.enums import FuzzThreshold, CCDMode


class FigConfig:
    """
        绘图参数
        y_log    是否绘制 对数纵坐标
        abs_mode 是否修改 结果绝对值
        max 截断上界
        scale 误差缩放系数
        cnt 每单位误差内的组数
    """
    Y_LOG = True
    ABS_MODE = False
    LOWER_BOUND: float = 1e-5
    MAX = 5
    CNT = 1000
    DTYPE_SCALE_THD = {
        torch.bfloat16: 250,
        torch.float16: 1e3,
        torch.float32: 1e5
    }


class Constant:
    WRAPPER_NAME = 'fuzz_wrapper'
    TORCH_FLOAT_PREFIX = 'torch.'
    DEVICE = 'device'
    META = 'meta'
    FILE_FLAGS = os.O_RDWR | os.O_TRUNC | os.O_CREAT
    FILE_MODES = stat.S_IRUSR | stat.S_IWUSR
    POOL_TASK_NUM = 64
    PRIORITY = [CCDMode.NPU, CCDMode.GPU, CCDMode.CPU]
    UP_INPUT_FILE = "up_input_file"


class CommonThd:
    # 装饰器在堆栈中的最大重复数量
    STACK_MAX_REPEATS = 2


class ThdConfig:
    # fuzz扰动前后输出符号翻转
    SYMBOL_FLIPPING = 8.0
    # 反向下界
    BACKWARD_OUTPUT_LOWER_BOUND = 1e-3
    # 输入噪音下界
    NOISE_INPUT_LOWER_BOUND = 1e-8
    # 比对一致
    COMP_CONSISTENT = 1.0
    # 预热算子初始阈值
    PREHEAT_INITIAL_THD = 2.05
    # 算子阈值更新的步长（* STEP or / STEP)
    API_THD_STEP = 2.0
    # 默认的预热阈值下界
    DEFAULT_PRE_THD: float = 1.0002
    # 不同dtype的预热阈值下界
    DTYPE_PRE_THD = {
        torch.float16: 1.002,
        torch.float32: 1.0002
    }
    PERTURBATION_VALUE_DICT: Dict = {
        torch.bfloat16: FuzzThreshold.BF16_THD.value,
        torch.float16: FuzzThreshold.F16_THD.value,
        torch.float32: FuzzThreshold.F32_THD.value,
        torch.float64: FuzzThreshold.F64_THD.value
    }
    ABS_TOL_VALUE_DICT: Dict = {
        torch.bfloat16: FuzzThreshold.BF16_THD.value,
        torch.float16: FuzzThreshold.F16_THD.value,
        torch.float32: FuzzThreshold.F32_THD.value,
        torch.float64: FuzzThreshold.F64_THD.value
    }

