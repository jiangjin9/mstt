# !/usr/bin/python3.7
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import abc
from abc import abstractmethod

from loguru import logger
from cc_debugger.common import utils
from cc_debugger.core.config import base_settings, config, device_settings
from cc_debugger.core.enums import PerturbationModeType, CCDMode, InputKey, Apis
from cc_debugger.core.exceptions import UnsupportedTypeException
from cc_debugger.decorator.common import CommonField
from cc_debugger.layers.fuzz_layer import FuzzLayer
from cc_debugger.models.models import HandlerParams, FuncResult
from cc_debugger.result_handlers.handler_factory import ForwardHandlerFactory
from cc_debugger.statistics.api_used import api_used_statistic
from cc_debugger.run_api.run_base import BaseRun, RemoteRun


class BaseForward(metaclass=abc.ABCMeta):

    def __init__(self, handler_params: HandlerParams):
        self.handler_params = handler_params

    @abstractmethod
    def get_result_fuzzed(self, handler_params: HandlerParams):
        pass

    def torch_api_fuzz(self):
        """
        装饰器实际执行逻辑
        :return:
        """
        args = self.handler_params.args
        kwargs = self.handler_params.kwargs
        result_fuzzed = self.get_result_fuzzed(self.handler_params)
        # 原输入得到原输出
        result_original = self.handler_params.origin_func(*args, **kwargs)
        self.handler_params.func_result = FuncResult(result_original=result_original, result_fuzzed=result_fuzzed)
        result = self.deal_fuzzed_and_original_result()
        logger.info('[{}] Staking completed.', self.handler_params.func_id)
        return result

    def get_compare_data(self):
        """
        获取待比较的扰动前后的输出/输入数据
        """
        # 通讯类算子对比输入（添加扰动前后的输入），其余算子对比输出
        if CommonField.DISTRIBUTED_OP not in self.handler_params.func_id:
            return
        # 提精度的时候，会对所有输入进行扰动，故针对整个args进行比较，其余只针对单个参数
        if device_settings.get(CCDMode.NPU).pert_type == PerturbationModeType.IMPROVE_PRECISION:
            fuzzed_value = self.handler_params.fuzzed_value[0]
            self.handler_params.func_result.result_original = self.handler_params.args
            self.handler_params.func_result.result_fuzzed = fuzzed_value
        else:
            self.handler_params.func_result = FuncResult(result_original=self.handler_params.args[self.
                                                         handler_params.index],
                                                         result_fuzzed=self.handler_params.fuzzed_value)

    def deal_fuzzed_and_original_result(self):
        """
        处理扰动前后算子的结果
        """
        result_original = self.handler_params.func_result.result_original
        self.get_compare_data()
        logger.info("current step: {}", config.current_step)
        # 只有需要预热且当前step小于最大预热step且算子需要预热才会进入预热处理（当算子已经满足预热策略条件会提前退出预热，后续将直接走check/fix）
        handler = ForwardHandlerFactory(which=base_settings.handler_type).create(func_id=self.handler_params.func_id,
                                                                                 device=self.handler_params.device)
        result = handler.handle(params=self.handler_params)
        api_used_statistic.normal_process_statistic(func_id=self.handler_params.func_id)
        # 由于通讯类算子是比较输入，则handler的返回是输入的结果，此时需要额外处理，直接返回原始输出
        if CommonField.DISTRIBUTED_OP in self.handler_params.func_id:
            result = result_original
        return result


class NpuForward(BaseForward):
    @staticmethod
    def fuzzed_result(origin_input_output: HandlerParams, fuzzed_value):
        """
        以加了扰动的值作为输入得到对应的输出

        :param origin_input_output:
        :param fuzzed_value:
        :return:
        """
        args = origin_input_output.args
        kwargs = origin_input_output.kwargs
        index = origin_input_output.index
        func = origin_input_output.origin_func
        if device_settings.get(CCDMode.NPU).pert_type == PerturbationModeType.IMPROVE_PRECISION:
            result = func(*fuzzed_value[0], **fuzzed_value[1])
            del fuzzed_value
            return result
        if index == 0:
            args2 = args[1:]
            if not args2:
                result_fuzzed = func(fuzzed_value, **kwargs)
            else:
                result_fuzzed = func(fuzzed_value, *args2, **kwargs)
        else:
            args2_front = args[:index]
            args2_rear = args[index + 1:]
            if not args2_rear:
                result_fuzzed = func(*args2_front, fuzzed_value, **kwargs)
            else:
                result_fuzzed = func(*args2_front, fuzzed_value, *args2_rear, **kwargs)
        return result_fuzzed

    def get_result_fuzzed(self, handler_params: HandlerParams):
        """
        对输入添加扰动，获取扰动后的结果
        """
        args = handler_params.args
        kwargs = handler_params.kwargs
        func_id = handler_params.func_id
        fuzz_layer = FuzzLayer(func_id=func_id)
        # 得到加了扰动之后的值
        is_added, fuzzed_value = fuzz_layer([args, kwargs] if device_settings.get(CCDMode.NPU).pert_type ==
                                                              PerturbationModeType.IMPROVE_PRECISION else args[
            handler_params.index])
        # 未加扰动的输入直接执行原函数返回
        if not is_added:
            api_used_statistic.not_added_statistic(func_id=func_id)
            raise UnsupportedTypeException()
        handler_params.fuzzed_value = fuzzed_value
        handler_params.input_type = fuzz_layer.input_type
        return self.fuzzed_result(origin_input_output=handler_params, fuzzed_value=fuzzed_value)


class OtherForward(BaseForward):
    def get_result_fuzzed(self, handler_params: HandlerParams):
        """
        将输入输出to到cpu或者gpu上运算获取结果
        """
        args = handler_params.args
        kwargs = handler_params.kwargs
        func_id = handler_params.func_id
        # 得到加了扰动之后的值
        inputs = {InputKey.ARGS.value: args, InputKey.KWARGS.value: kwargs}
        inputs = utils.convert_tensor_to_device(inputs)
        br = BaseRun(func_id, inputs, handler_params.device.value)
        if handler_params.device == CCDMode.CPU:
            res = br.cpu_run()
        else:
            res = RemoteRun.run_remote_result(func_id, inputs, Apis.API_RESULT.value)
        handler_params.fuzzed_value = [i for i in inputs.values()]
        return res
