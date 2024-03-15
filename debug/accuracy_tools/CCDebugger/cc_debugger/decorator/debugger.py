import traceback
from functools import wraps
from typing import List

from loguru import logger

from cc_debugger.core.config import base_settings, config
from cc_debugger.core.const import Constant
from cc_debugger.core.enums import CCDMode
from cc_debugger.core.exceptions import UnsupportedTypeException
from cc_debugger.decorator.common import check, data_pre_deal, is_to_preheat
from cc_debugger.decorator.dec_backward import CustomHookModule
from cc_debugger.decorator.dec_forward import OtherForward, NpuForward
from cc_debugger.models.models import HandlerParams
from cc_debugger.statistics.api_used import api_used_statistic


class DebuggerForwardFactory:
    forward_debugger = {
        CCDMode.CPU: OtherForward,
        CCDMode.GPU: OtherForward,
        CCDMode.NPU: NpuForward
    }

    @staticmethod
    def create_debugger(cc_mode: CCDMode = None):
        if not cc_mode:
            cc_mode = CCDMode.NPU
        debugger = DebuggerForwardFactory.forward_debugger.get(cc_mode)
        if debugger:
            return debugger
        else:
            raise ValueError(f"Invalid run debugger mode: {base_settings.mode}:{cc_mode}")


def start_cc_debugger(handler_params: HandlerParams):
    step_start = 0
    if base_settings.range_fuzz:
        step_start = base_settings.step_start
    result = {}
    for device, step in base_settings.ccd_mode.items():
        if (config.current_step - step_start) % (step + 1) == 0:
            handler_params.device = device
            cc_debugger = DebuggerForwardFactory.create_debugger(device)(handler_params)
            result[device] = cc_debugger.torch_api_fuzz()
    for device in Constant.PRIORITY:
        if device in result.keys():
            return result[device]
    raise UnsupportedTypeException()


def decorate_forward_function(func, func_id=None):
    """
    装饰器
    """

    if not func_id:
        func_id = func.__name__

    @wraps(func)
    def fuzz_wrapper(*args, **kwargs):
        try:
            if check(func_id):
                handler_params = data_pre_deal(func_id, func, *args, **kwargs)
                return start_cc_debugger(handler_params)
        except Exception as e:
            logger.error('[{}] Error: {}', func_id, e)
            logger.error('[{}] Error detail: {}', func_id, traceback.format_exc())
        finally:
            api_used_statistic.save_to_file()
        return func(*args, **kwargs)

    return fuzz_wrapper


def backward_pre_handle(func_id):
    step_start = 0
    is_preheat = False
    handle_device: List = list()
    if base_settings.range_fuzz:
        step_start = base_settings.step_start
    for device, step in base_settings.ccd_mode.items():
        if (config.current_step - step_start) % (step + 1) != 0:
            continue
        handle_device.append(device)
        is_preheat = is_preheat or is_to_preheat(func_id, device)
    return is_preheat, handle_device


def decorate_backward_function(func, func_id=None):
    if not func_id:
        func_id = func.__name__

    @wraps(func)
    def fuzz_wrapper(*args, **kwargs):
        try:
            logger.info("current step: {}", config.current_step)
            is_preheat, handle_device = backward_pre_handle(func_id)
            if len(handle_device) > 0 and check(func_id):
                handler_params = data_pre_deal(func_id, func, *args, **kwargs)
                cus_hook = CustomHookModule(handler_params.func_id, func, is_preheat, handle_device)
                result = cus_hook(*args, **kwargs)
                api_used_statistic.normal_process_statistic(func_id=func_id)
                return result
        except Exception as e:
            logger.error("{}: {}", func_id, e, exc_info=True)
        finally:
            api_used_statistic.save_to_file()
        return func(*args, **kwargs)

    return fuzz_wrapper

