#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import os
import torch
from loguru import logger
from cc_debugger.core.config import config, device_settings, base_settings
from cc_debugger.core.const import ThdConfig
from cc_debugger.core.enums import PerturbationModeType, CCDMode
from cc_debugger.core.exceptions import UnsupportedTypeException
from cc_debugger.common.utils import Tools, compare_seq
from cc_debugger.result_handlers.check_handler import CheckHandler
from cc_debugger.result_handlers.preheat_handler import PreheatHandler
from cc_debugger.result_handlers.relative_handler import RelativeHandler
from cc_debugger.statistics.api_preheat_counter import preheat_counter
from cc_debugger.statistics.api_used import api_used_statistic

torch.set_printoptions(precision=10)


class BackwardHandler:
    """
    BackwardHandler

    """

    def __init__(self, func_id, preheat_grad, device, *args):
        self.func_id = func_id
        self.preheat_grad = preheat_grad
        self.device: CCDMode = device
        self.thd = 1.0
        self.args = args

    def handle(self, origin_grad, fuzz_grad, index, save_flag=False):
        is_consistent = True
        try:
            # check_handle只针对浮点型
            if isinstance(fuzz_grad, bool) or not Tools.check_output_type(fuzz_grad):
                return True
            if self.device == CCDMode.NPU:
                ratio, is_consistent = CheckHandler.npu_compare(origin_grad, fuzz_grad, self.func_id)
            else:
                is_consistent = CheckHandler.other_compare(origin_grad, fuzz_grad, self.func_id, self.device)
                ratio = []
            if not is_consistent and save_flag:
                self.save_unequal_result(origin_grad, fuzz_grad, ratio, index)
        except Exception as e:
            logger.error(e)
        return is_consistent

    def get_compare_ratio(self, origin_grad, fuzz_grad):
        if isinstance(origin_grad, bool) or not Tools.check_output_type(origin_grad):
            raise UnsupportedTypeException
        dtype = Tools.get_first_tensor(origin_grad).dtype
        # 获取数据的dtype并得到对应的精度e, 默认精度为0.0001
        if device_settings.get(CCDMode.NPU).pert_type == PerturbationModeType.NO_CHANGE.value:
            self.thd = ThdConfig.COMP_CONSISTENT
        else:
            self.thd = ThdConfig.DTYPE_PRE_THD.get(dtype, ThdConfig.DTYPE_PRE_THD.get(torch.float32))
        new_thd = config.api_thd.get(self.func_id)
        self.thd = float(new_thd) if new_thd and float(new_thd) > self.thd else self.thd
        ratio = Tools.all_ratio_calculate(origin_grad, fuzz_grad)
        logger.debug("[{}] ratios [{}]", self.func_id, ratio)
        return ratio

    def save_unequal_result(self, origin_grad, fuzz_grad, ratio, index):
        """
        保存不一致的输入输出
        :param origin_grad:
        :param fuzz_grad:
        :param ratio:
        :param index
        """
        # dump fuzz和原始输入和输出数据
        mode_path = config.check_dir.joinpath(f'{base_settings.mode.value}_{self.device.value}')
        dir_name = f'{os.getpid()}_{self.func_id}'
        ratio_str = ','.join([str(r) for r in ratio])
        file_path = mode_path.joinpath(f"{dir_name}_{ratio_str}")
        os.makedirs(file_path, exist_ok=True)

        input_path = f'{file_path}/inputs.p'
        CheckHandler.dump_inputs(self.func_id, input_path, self.args, None)
        fuzz_output_path = f'{file_path}/fuzz_grad_{index}.p'
        CheckHandler.dump_outputs(self.func_id, fuzz_output_path, fuzz_grad)
        origin_output_path = f'{file_path}/origin_grad_{index}.p'
        CheckHandler.dump_outputs(self.func_id, origin_output_path, origin_grad)

        CheckHandler.save_unequal_result_summary(str(mode_path), self.func_id, str(ratio))

        logger.debug('[{}] Maximum value has been refreshed.', self.func_id)


class BackwardPreheatHandler(BackwardHandler):
    def handle(self, origin_grad, fuzz_grad, index, save_flag=False):
        """
        预热只走vjp模式
        """
        if not save_flag:
            return False
        # 第0步统计各个api被调用的次数，用于预热采样
        if config.current_step == 0:
            api_used_statistic.one_step_used_func_dict_statistic(func_id=self.func_id)
            return True
        # 当前step中func_id被调用的次数+1，用于预热采样
        preheat_counter.add_api_called_time(self.func_id)
        is_consistent = True
        if not PreheatHandler.is_take_a_sample(self.func_id):
            return is_consistent
        logger.debug("{} enter backward preheat", self.func_id)
        ratio, is_consistent = CheckHandler.npu_compare(origin_grad, fuzz_grad, self.func_id)
        npu_and_cpu_cons = compare_seq(origin_grad, self.preheat_grad[index])
        logger.debug("{}: fuzz_ratio: {}, is_cons: {}", self.func_id, ratio, npu_and_cpu_cons)
        PreheatHandler.preheat(ratio, npu_and_cpu_cons, self.func_id)
        if not is_consistent and save_flag:
            self.save_unequal_result(origin_grad, fuzz_grad, ratio, index)
        return is_consistent


class BackwardRelativeHandler(BackwardHandler):
    """
    直方图只走vjp模式
    """
    def handle(self, origin_grad, fuzz_grad, index, save_flag=False):
        if not save_flag:
            return False
        input_dtype = Tools.get_first_tensor(self.args).dtype
        RelativeHandler.err_dist_hist(origin_grad, fuzz_grad, input_dtype, self.func_id)
        return True


