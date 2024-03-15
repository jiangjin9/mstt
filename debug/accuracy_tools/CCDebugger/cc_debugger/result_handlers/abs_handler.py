#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
"""
抽象的结果处理类

"""
import abc
import os
import pickle
from copy import deepcopy
from typing import Any
import torch
from loguru import logger
from cc_debugger.core.config import config, base_settings
from cc_debugger.core.const import Constant
from cc_debugger.core.enums import TensorFloatType
from cc_debugger.models.models import HandlerParams, NormResult
from cc_debugger.common.utils import Tools


class AbsHandler(metaclass=abc.ABCMeta):

    def __init__(self, func_id):
        self.func_id = func_id

    @staticmethod
    def generate_norm_result(norm: float, input_type: TensorFloatType) -> NormResult:
        """
        构建NormResult类

        :param norm: 范数
        :param input_type: cc_debugger.decorate_torch.TensorFloatType类
        :return: cc_debugger.decorate_torch.NormResult类
        """
        norm_result = NormResult()
        norm_result.set_value(norm=norm, intput_type=input_type)
        return norm_result

    @staticmethod
    def param_copy(param_value):
        """
        Copy Parameter Values.
        :param param_value: param value.
        :return: param_value duplicate
        """
        if isinstance(param_value, torch.Tensor):
            return param_value.detach().to('cpu')
        if isinstance(param_value, (list, tuple)):
            return type(param_value)(AbsHandler.param_copy(i) for i in param_value)
        if isinstance(param_value, dict):
            return {k: AbsHandler.param_copy(v) for k, v in param_value.items()}
        return deepcopy(param_value)

    @abc.abstractmethod
    def handle(self, params: HandlerParams) -> Any:
        pass

    @staticmethod
    def dump_inputs(func_id, file_path: str, *args, **kwargs):
        """
        dump输入数据
        """
        param_dict = dict()
        try:
            param_dict['args'] = AbsHandler.param_copy(args)
            param_dict['kwargs'] = AbsHandler.param_copy(kwargs)

            with os.fdopen(os.open(file_path, Constant.FILE_FLAGS, Constant.FILE_MODES), "wb") as f:
                pickle.dump(param_dict, f)
        except Exception as e:
            logger.error("{} save inputs error: {}", func_id, e)

    @staticmethod
    def dump_outputs(func_id, file_path: str, outputs):
        try:
            with os.fdopen(os.open(file_path, Constant.FILE_FLAGS, Constant.FILE_MODES), "wb") as f:
                pickle.dump(outputs, f)
        except Exception as e:
            logger.error("{} save outputs error: {}", func_id, e)

    def save_unequal_result(self, params: HandlerParams, ratio: list, file_path=config.check_dir):
        """
        和已知的范数进行比较 得到当前的最大值
        :param params:
        :param ratio:
        :param file_path: 文件输出地址
        """
        device_path = file_path.joinpath(f'{base_settings.mode.value}_{params.device.value}')
        dir_name = f'{os.getpid()}_{self.func_id}'

        ratio_str = ','.join([str(r) for r in ratio])
        if len(ratio_str) != 0:
            dir_name += f'_{ratio_str}'

        dir_path = device_path.joinpath(dir_name)
        os.makedirs(dir_path, exist_ok=True)

        self.dump_inputs(self.func_id, f'{dir_path}/inputs.p', params.args, params.kwargs)
        self.dump_outputs(self.func_id, f'{dir_path}/fuzz_outputs.p', params.func_result.result_fuzzed)
        self.dump_outputs(self.func_id, f'{dir_path}/origin_outputs.p', params.func_result.result_original)
        self.save_unequal_result_summary(device_path, self.func_id, ratio_str)

        logger.debug('[{}] Maximum value has been refreshed.', self.func_id)

    @staticmethod
    def save_unequal_result_summary(file_path: str, func_id: str, ratio_str: str = ''):
        logger.info('save_unequal_result_summary')
        record = (os.getpid(), base_settings.mode.value, func_id, ratio_str)
        result_header = ('pid', 'mode', 'func_id', 'ratio')
        csv_output_path = f'{file_path}/unequal_result_summary.csv'
        Tools.write_data_to_csv([record], result_header, csv_output_path)
