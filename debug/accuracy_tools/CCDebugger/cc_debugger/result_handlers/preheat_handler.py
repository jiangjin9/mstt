#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import torch
import math
from typing import Any
from loguru import logger
from cc_debugger.core.config import device_settings, config
from cc_debugger.common.utils import Tools, convert_tensor_to_device, compare_seq
from cc_debugger.core.const import ThdConfig
from cc_debugger.core.enums import CCDMode
from cc_debugger.models.models import HandlerParams
from cc_debugger.result_handlers.check_handler import CheckHandler
from cc_debugger.statistics.api_used import api_used_statistic
from cc_debugger.statistics.api_preheat_counter import preheat_counter

torch.set_printoptions(precision=10)


class PreheatHandler(CheckHandler):
    """
    CheckLayer的handler

    """

    @staticmethod
    def adjust_threshold(step, func_id):
        """
        更新阈值
        如果当前step已经检测出反例，则退出预热模式
        """
        # 当前step是否进行衰减
        con_ratio = list()
        incon_ratio = list()
        for ratio, is_correct in config.api_compare.get(step).get(func_id):
            if is_correct:
                con_ratio.append(ratio)
            else:
                incon_ratio.append(ratio)
        # 只有正例和负例都存在
        if con_ratio and incon_ratio:
            if min(incon_ratio) > max(con_ratio):
                config.api_thd[func_id] = min(min(incon_ratio), config.api_thd[func_id])
                config.api_preheat[func_id] = False
            else:
                # TODO 正负例阈值交叉
                pass
        # 只存在正例
        elif con_ratio:
            # 存在误报
            if max(con_ratio) > config.api_thd[func_id]:
                # TODO 对cpu结果升精度，检验是否cpu误报
                # TODO cpu误报，打印cpu异常，忽视该算子
                config.api_thd[func_id] = 1 + ((config.api_thd[func_id] - 1) * ThdConfig.API_THD_STEP)
            else:
                config.api_thd[func_id] = 1 + ((config.api_thd[func_id] - 1) / ThdConfig.API_THD_STEP)
        # 只存在负例
        else:
            config.api_thd[func_id] = min(min(incon_ratio), config.api_thd[func_id])
            config.api_preheat[func_id] = False

    @staticmethod
    def preheat(fuzz_ratio, is_consistent: bool, func_id):
        """
        预热，更新算子的比对阈值
        :param fuzz_ratio 扰动前后输出的比值
        :param is_consistent npu和cpu的输出结果比对是否一致
        :param func_id
        """
        fuzz_ratio = fuzz_ratio[0]
        # warmup
        current_step = config.current_step
        # 存储当前step算子调用的次数
        if func_id not in config.api_thd.keys():
            config.api_thd[func_id] = ThdConfig.PREHEAT_INITIAL_THD
        # 存储当前step所有扰动前后的输出比值和对应npu、cpu的比对结果
        if current_step not in config.api_compare.keys():
            config.api_compare[current_step] = dict()
        if func_id not in config.api_compare[current_step]:
            config.api_compare[current_step][func_id] = list()
        config.api_compare[current_step][func_id].append((fuzz_ratio, is_consistent))

        preheat_counter.add_func_sampled_time(func_id)
        if PreheatHandler.is_need_adjust_threshold(func_id):
            try:
                PreheatHandler.adjust_threshold(current_step, func_id)
            except AttributeError as e:
                logger.error(e)
        api_used_statistic.update_api_thd()

    @staticmethod
    def is_need_adjust_threshold(func_id) -> bool:
        current_step = config.current_step
        # 每一步应该采集的样本数
        sample_count_per_step = PreheatHandler.get_sample_count_per_step(func_id)
        # 已经采集的样本数
        sampled_time = preheat_counter.get_func_sampled_time(func_id)

        res = sampled_time >= sample_count_per_step
        if res:
            logger.info(f'[preheat need_adjust_threshold]  curr_step: {current_step}, '
                        f'func_id: {func_id}, sampled_time: {sampled_time} / {sample_count_per_step}')
        return res

    @staticmethod
    def compare_npu_and_cpu(params: HandlerParams):
        """
        比较cpu和npu的执行结果是否满足上千双万的标准
        """
        args = convert_tensor_to_device(params.args)
        kwargs = convert_tensor_to_device(params.kwargs)
        cpu_result = params.origin_func(*args, **kwargs)
        del args
        del kwargs
        origin_result = params.func_result.result_original
        is_consistent = compare_seq(origin_result, cpu_result)
        return is_consistent

    @staticmethod
    def is_take_a_sample(func_id) -> bool:
        """
        是否采集
        使用均匀采集策略（统计第0个step中api调用次数，均分到preheat_step步内进行采集）
        """
        need_sample_set = PreheatHandler.get_need_sample_set(func_id)
        # 当前是第几次调用
        curr_called_seq = preheat_counter.get_api_called_time(func_id)
        # 是否采集
        res = curr_called_seq in need_sample_set
        if res:
            total_count = api_used_statistic.one_step_used_func_dict.get(func_id, 0)
            logger.info(f'[preheat sample]  curr_step: {config.current_step}, func_id: {func_id}, '
                        f'curr_called_seq: {curr_called_seq} / {total_count}')
        return res

    @staticmethod
    def get_sample_count_per_step(func_id) -> int:
        """
        获取每一个step中应该采集的样本数
        """
        total_count = api_used_statistic.one_step_used_func_dict.get(func_id, 0)
        preheat_step = device_settings[CCDMode.NPU].preheat_step
        max_sample = device_settings[CCDMode.NPU].max_sample
        return min(math.ceil(total_count / preheat_step), max_sample)

    @staticmethod
    def get_need_sample_set(func_id) -> set:
        """
        需要采集的api调用时机（第几次调用）集合
        """
        # 一个step中当前api调用的总次数
        total_count = api_used_statistic.one_step_used_func_dict.get(func_id, 0)
        # 每一步应该采集的样本数
        sample_count_per_step = PreheatHandler.get_sample_count_per_step(func_id)
        need_sample_set = set()
        preheat_step = device_settings[CCDMode.NPU].preheat_step
        for i in range(1, sample_count_per_step + 1):
            count = (preheat_step * (i - 1) + config.current_step) % total_count
            if count == 0:
                count = total_count
            need_sample_set.add(count)
        return need_sample_set

    def handle(self, params: HandlerParams) -> Any:
        """
        :param params: cc_debugger.models.models.HandlerParams类
        :return:
        """
        # 计算出当前api的2个ratio，y1：y2
        origin_output = params.func_result.result_original
        fuzz_output = params.func_result.result_fuzzed
        # 第0步统计各个api被调用的次数，用于预热采样
        if config.current_step == 0:
            api_used_statistic.one_step_used_func_dict_statistic(func_id=params.func_id)
            return origin_output
        # 当前step中func_id被调用的次数+1，用于预热采样
        preheat_counter.add_api_called_time(self.func_id)

        if not self.is_take_a_sample(self.func_id):
            return origin_output

        try:
            # check_handle只针对浮点型
            if isinstance(fuzz_output, bool) or not Tools.check_output_type(fuzz_output):
                return params.func_result.result_original
            fuzz_ratio, npu_consistent = self.npu_compare(origin_output, fuzz_output, self.func_id)
            if not npu_consistent:
                self.save_unequal_result(params, fuzz_ratio, config.preheat_dir)
            npu_and_cpu_cons = self.compare_npu_and_cpu(params)
            logger.debug("{}: fuzz_ratio: {}, is_cons: {}", self.func_id, fuzz_ratio, npu_and_cpu_cons)
            self.preheat(fuzz_ratio, npu_and_cpu_cons, self.func_id)
        except Exception as e:
            logger.error("api_name: {}, {}", self.func_id, e)
            return params.func_result.result_original
        logger.debug('[{}] preheat layer finished.', self.func_id)
        # 和已知的范数进行比较 得到当前的最大值
        return params.func_result.result_original
