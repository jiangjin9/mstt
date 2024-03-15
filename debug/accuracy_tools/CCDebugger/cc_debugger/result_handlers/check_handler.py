#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Any, Tuple
import torch
from loguru import logger
from cc_debugger.common import utils
from cc_debugger.core.config import device_settings, config
from cc_debugger.common.utils import Tools
from cc_debugger.core.const import ThdConfig
from cc_debugger.core.enums import PerturbationModeType, CCDMode
from cc_debugger.models.models import HandlerParams
from cc_debugger.result_handlers.abs_handler import AbsHandler

torch.set_printoptions(precision=10)


class CheckHandler(AbsHandler):
    """
    CheckLayer的handler

    """

    @staticmethod
    def npu_compare(origin_output, fuzz_output, func_id) -> Tuple[list, bool]:
        """
        npu使用比值，其余使用相对误差
        """
        dtype = Tools.get_first_tensor(fuzz_output).dtype
        # 获取数据的dtype并得到对应的精度e, 默认精度为0.0001
        if device_settings.get(CCDMode.NPU).pert_type == PerturbationModeType.NO_CHANGE:
            e = ThdConfig.COMP_CONSISTENT
        else:
            e = ThdConfig.DTYPE_PRE_THD.get(dtype, ThdConfig.DTYPE_PRE_THD.get(torch.float32))
        new_thd = config.api_thd.get(func_id)
        e = float(new_thd) if new_thd and float(new_thd) > e else e
        ratio = Tools.all_ratio_calculate(origin_output, fuzz_output)
        logger.debug("[{}] ratio [{}]", func_id, ratio)
        is_consistent = True
        for r in ratio:
            if r > e or r < 1 / e:
                is_consistent = False
                break
        return ratio, is_consistent

    @staticmethod
    def other_compare(origin_output, fuzz_output, func_id, device) -> bool:
        is_consistent = utils.compare_seq(origin_output, fuzz_output)
        logger.debug("[{}] [{}] [{}]", func_id, device, is_consistent)
        return is_consistent

    def handle(self, params: HandlerParams) -> Any:
        """

        :param params: cc_debugger.models.models.HandlerParams类
        :return:
        """
        # 计算出当前api的2个ratio，y1：y2
        fuzz_output = params.func_result.result_fuzzed
        original_output = params.func_result.result_original
        try:
            # check_handle只针对浮点型
            if isinstance(fuzz_output, bool) or not Tools.check_output_type(fuzz_output):
                return params.func_result.result_original
            if params.device == CCDMode.NPU:
                ratio, is_consistent = self.npu_compare(original_output, fuzz_output, self.func_id)
                if not is_consistent:
                    self.save_unequal_result(params, ratio)
            else:
                is_consistent = self.other_compare(original_output, fuzz_output, self.func_id, params.device)
                if not is_consistent:
                    self.save_unequal_result(params, [])
        except Exception as e:
            logger.error(e)
            return params.func_result.result_original
        logger.debug('[{}] Check layer finished.', self.func_id)
        # 和已知的范数进行比较 得到当前的最大值
        return params.func_result.result_original
