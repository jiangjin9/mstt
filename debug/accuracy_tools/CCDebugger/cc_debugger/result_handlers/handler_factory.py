#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
"""
工厂类

"""
from cc_debugger.decorator.common import is_to_preheat
from cc_debugger.result_handlers.backward_handler import BackwardHandler, BackwardRelativeHandler
from cc_debugger.result_handlers.backward_handler import BackwardPreheatHandler
from cc_debugger.result_handlers.preheat_handler import PreheatHandler
from cc_debugger.result_handlers.relative_handler import RelativeHandler
from cc_debugger.core.enums import HandlerType, CCDMode
from cc_debugger.core.exceptions import UnsupportedTypeException
from cc_debugger.result_handlers.check_handler import CheckHandler
from cc_debugger.result_handlers.fix_handler import FixHandler


class ForwardHandlerFactory:
    """
    Forward Handler的工厂类

    """

    def __init__(self, which):
        self.which = which

    result_handlers = {
        HandlerType.CHECK: CheckHandler,
        HandlerType.FIX: FixHandler,
        HandlerType.RELATIVE: RelativeHandler,
        HandlerType.PREHEAT: PreheatHandler
    }

    def create(self, func_id: str, device: CCDMode = CCDMode.NPU):
        if is_to_preheat(func_id, device):
            return PreheatHandler(func_id=func_id)
        handler = self.result_handlers.get(self.which)
        if handler:
            return handler(func_id=func_id)
        else:
            raise UnsupportedTypeException()


class BackwardHandlerFactory:
    """
    backward Handler的工厂类

    """

    def __init__(self, which):
        self.which = which

    result_handlers = {
        HandlerType.CHECK: BackwardHandler,
        HandlerType.RELATIVE: BackwardRelativeHandler,
        HandlerType.PREHEAT: BackwardPreheatHandler
    }

    def create(self):
        handler = self.result_handlers.get(self.which)
        if handler:
            return handler
        else:
            raise UnsupportedTypeException()
