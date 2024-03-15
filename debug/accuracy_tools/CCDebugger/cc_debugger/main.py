#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import importlib
import inspect
from functools import wraps
from pathlib import Path
try:
    import torch_npu
except ImportError:
    pass
import torch
from loguru import logger
from torch.jit._state import disable as jit_disable
from cc_debugger.statistics.api_preheat_counter import preheat_counter
from cc_debugger.statistics.api_used import api_used_statistic
from cc_debugger.core.config import base_settings, config, device_settings
from cc_debugger.core.enums import CCDMode, ModeType
from cc_debugger.decorator.debugger import decorate_forward_function, decorate_backward_function

_ROUTER = {
    ModeType.FORWARD: decorate_forward_function,
    ModeType.BACKWARD: decorate_backward_function
}


def on_before_iter():
    config.current_step += 1

    is_preheat = device_settings.get(CCDMode.NPU).is_preheat
    if config.current_step == 0:
        # cdd在step==0时才开始正式执行
        config.is_running = True
        # 初始化预热相关参数
        if is_preheat and CCDMode.NPU in base_settings.ccd_mode:
            config.api_preheat = {i: True for i in config.test_apis}
    elif config.current_step == 1 and is_preheat:
        # 统计未被预热的api
        no_preheat: list = api_used_statistic.func_no_preheat_list_statistic()
        if len(no_preheat) > 0:
            logger.warning('some apis will not be preheated: {}', ','.join(no_preheat))
    # 每一步都要重置预热计数器
    if is_preheat:
        preheat_counter.reset()
    # 判断是否是范围插装，如是则只插装指定范围step
    if base_settings.range_fuzz:
        if config.current_step < base_settings.step_start or config.current_step > base_settings.step_end:
            config.is_running = False


def iter_tracer(func):
    @wraps(func)
    def func_wrapper(*args, **kwargs):
        result = func(*args, **kwargs)
        on_before_iter()
        return result

    return func_wrapper


def cc_debugger():
    """
    插桩入口

    :return:
    """
    if not base_settings.ccd_flag:
        return
    jit_disable()
    torch.utils.data.dataloader._BaseDataLoaderIter.__next__ = iter_tracer(torch.utils.data.dataloader.
                                                                           _BaseDataLoaderIter.__next__)
    blacklists = list()
    fuzz_apis = list()

    logger.info('Start fuzz plugging.')
    data_path = Path(__file__).parent.joinpath("data")
    blacklists_file_path = data_path.joinpath('torch_api_blacklists.txt')
    with open(blacklists_file_path, 'r') as f:
        for line in f:
            blacklists.append(line.strip())

    fuzz_api_file_path = data_path.joinpath('torch_api.txt')
    with open(fuzz_api_file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line not in blacklists:
                fuzz_apis.append(line.strip())
    config.test_apis = fuzz_apis

    api_file_path = data_path.joinpath('torch_api_all.txt' if base_settings.record_flag else "torch_api.txt")
    with open(api_file_path, 'r') as f:
        lines = f.readlines()
        for line in lines:
            hijack(line.strip())


def get_wrapper_obj(orig_func, api_name, module_obj):
    if inspect.isclass(orig_func):
        wrapped_obj = orig_func
    # for torch.Tensor.xx, it has no __init__
    elif module_obj == torch.Tensor and callable(orig_func):
        wrapped_obj = _ROUTER.get(base_settings.mode)(orig_func, api_name)
    elif callable(orig_func):
        wrapped_obj = _ROUTER.get(base_settings.mode)(orig_func, api_name)
    else:
        wrapped_obj = orig_func
    return wrapped_obj


def get_module(api_name):
    func_name_list = api_name.split('.')
    func_name = func_name_list[-1]
    module_obj = importlib.import_module(func_name_list[0])
    for i, module_name in enumerate(func_name_list[1:-1]):
        if not hasattr(module_obj, module_name):
            importlib.import_module(f"{'.'.join(func_name_list[:i + 2])}")
        module_obj = getattr(module_obj, module_name)
    orig_func = getattr(module_obj, func_name)

    return module_obj, orig_func


def hijack(api_name):
    if len(api_name.strip()) == 0:
        return
    try:
        func_name = api_name.split('.')[-1]
        module_obj, origin_func = get_module(api_name)
        wrapped_obj = get_wrapper_obj(origin_func, api_name, module_obj)
        setattr(module_obj, func_name, wrapped_obj)
    except (AttributeError, ModuleNotFoundError, AssertionError, TypeError) as e:
        logger.warning("Failed decorator {}: {}", api_name, e)
    except Exception as e:
        logger.error("Failed decorator {}: {}", api_name, e)
