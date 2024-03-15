#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Tuple, Callable
import torch
from loguru import logger
from cc_debugger.common.utils import Tools
from cc_debugger.core.config import base_settings, config, device_settings
from cc_debugger.core.const import Constant
from cc_debugger.core.enums import CCDMode
from cc_debugger.core.exceptions import UnsupportedTypeException
from cc_debugger.models.models import HandlerParams
from cc_debugger.statistics.api_used import api_used_statistic


class CommonField:
    FUZZ_TENSOR = "fuzz_tensor"
    REQUIRES_GRAD = "requires_grad"
    MY_HOLD_PLACE = "my_hold_place"
    DEVICE = "device"
    DISTRIBUTED_OP = "torch.distributed"


def type_check(args: Tuple) -> int:
    """
    类型校验

    """
    for i, arg in enumerate(args):
        logger.debug('arg type: {}', type(arg))
        if torch.is_tensor(arg):
            # 不处理meta tensor
            if arg.is_meta:
                continue
            if not Tools.is_float(inputs=arg):
                continue
            return i
        if Tools.is_iterable(v=arg):
            return i
    # 未找到符合要求的类型入参
    return -1


def check(func_id):
    if not config.is_running:
        return False
    # 如果RECORD_FLAG为True,则需统计模型运行中所有算子
    if base_settings.record_flag:
        api_used_statistic.used_api_statistic(func_id=func_id)
    if base_settings.single_fuzz:
        current_api = config.test_apis[config.current_step % len(config.test_apis)]
        if current_api != func_id:
            return False
    # RECORD_FLAG模式下，插装算子分为两类（所有torch算子和待扰动算子），所以此处需过滤非扰动算子
    if func_id.startswith(Constant.TORCH_FLOAT_PREFIX) and func_id not in config.test_apis:
        return False
    api_used_statistic.called_statistic(func_id=func_id)
    # 存储所有调用函数
    funcs = Tools.get_function_names()
    api_used_statistic.used_func_statistic(funcs=funcs)
    # 判断算子是不是递归调用
    if Tools.is_stack_full(func_id=func_id):
        api_used_statistic.not_stack_statistic(func_id=func_id)
        logger.warning('[{}] Stack full. Exit staking.', func_id)
        return False
    return True


def data_pre_deal(func_id, func: Callable, *args, **kwargs):
    handler_params = HandlerParams()
    handler_params.func_id = func_id
    handler_params.args = args
    handler_params.kwargs = kwargs
    handler_params.origin_func = func
    index = type_check(args)
    if index == -1:
        api_used_statistic.not_input_param_statistic(func_id=func_id)
        raise UnsupportedTypeException()
    handler_params.index = index
    return handler_params


def is_to_preheat(func_id: str, device: CCDMode = CCDMode.NPU):
    if device != CCDMode.NPU:
        return False
    if not config.api_preheat.get(func_id):
        return False
    if config.current_step >= device_settings.get(CCDMode.NPU).preheat_step:
        return False
    return True
