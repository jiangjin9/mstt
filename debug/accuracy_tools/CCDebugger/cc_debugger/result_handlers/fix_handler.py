#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Any
from loguru import logger
from cc_debugger.common.utils import Tools
from cc_debugger.models.models import HandlerParams
from cc_debugger.result_handlers.check_handler import CheckHandler


class FixHandler(CheckHandler):
    """
    FixLayer的handler

    """

    # 这里传入精度参数e，默认万分之一
    # fixhandle不同于checkhandle，当检测到r不属于区间时，会把高精度的结果返回。

    def handle(self, params: HandlerParams) -> Any:
        """

        :param params: cc_debugger.models.models.HandlerParams类
        :return:
        """
        # bai chuan测试中，直接返回高精度结果
        # 获取数据的dtype并得到对应的精度e, 默认精度为0.0001
        origin_output = params.func_result.result_original
        fuzz_output = params.func_result.result_fuzzed
        try:
            logger.debug('[{}] fix handler start.', self.func_id)
            return Tools.convert_fuzz_output_to_origin_output(origin_output, fuzz_output)
        except Exception as e:
            logger.error(e)
            return params.func_result.result_original


