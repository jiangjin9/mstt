#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import json
import os
from pathlib import Path
from typing import Dict

from loguru import logger

from cc_debugger.core.config import config
from cc_debugger.core.const import Constant


class ApiUsed:
    """
    torch算子使用情况统计

    """

    def __init__(self):
        # 触发插桩的api
        self.called_api_dict: Dict = dict()
        # 正常流程结束的api
        self.normal_process_api_dict: Dict = dict()
        # 异常结束的api
        self.exception_api_dict: Dict = dict()
        # 不满足条件而退出的api(堆栈限制)
        self.not_stack_api_dict: Dict = dict()
        # 入参不满足要求的api
        self.not_input_param_api_dict: Dict = dict()
        # 入参未添加扰动的api
        self.not_added_api_dict: Dict = dict()
        # 模型中所有用到的api
        self.used_api_dict: Dict = dict()
        # 模型中所有调用函数
        self.used_fuc_dict: Dict = dict()
        # 所有算子的阈值
        self.api_thd: Dict = dict()
        # 一个step调用的api（第0步）
        self.one_step_used_func_dict: Dict = dict()
        # 未被预热的api
        self.func_no_preheat_list: list = []

    @staticmethod
    def totalization(operand: Dict, func_id: str):
        """
        对api被调用次数进行累加操作

        :param operand:
        :param func_id:
        :return:
        """
        api_count = operand.get(func_id)
        if api_count:
            operand[func_id] += 1
        else:
            operand[func_id] = 1

    def called_statistic(self, func_id: str):
        """
        统计算子进入装饰器的次数

        :param func_id:
        :return:
        """
        self.totalization(operand=self.called_api_dict, func_id=func_id)

    def normal_process_statistic(self, func_id: str):
        """
        正常流程结束的算子统计

        :param func_id:
        :return:
        """
        self.totalization(operand=self.normal_process_api_dict, func_id=func_id)

    def exception_statistic(self, func_id: str):
        """
        异常结束的算子统计

        :param func_id:
        :return:
        """
        self.totalization(operand=self.exception_api_dict, func_id=func_id)

    def not_stack_statistic(self, func_id: str):
        """
        堆栈限制而退出的算子统计

        :param func_id:
        :return:
        """
        self.totalization(operand=self.not_stack_api_dict, func_id=func_id)

    def not_input_param_statistic(self, func_id: str):
        """
        不符合要求的类型入参的算子统计

        :param func_id:
        :return:
        """
        self.totalization(operand=self.not_input_param_api_dict, func_id=func_id)

    def not_added_statistic(self, func_id: str):
        """
        未添加扰动而退出的算子统计

        :param func_id:
        :return:
        """
        self.totalization(operand=self.not_added_api_dict, func_id=func_id)

    def used_api_statistic(self, func_id: str):
        """
        模型中所有用到的算子统计

        :param func_id:
        :return:
        """
        self.totalization(operand=self.used_api_dict, func_id=func_id)

    def used_func_statistic(self, funcs: set):
        """
        模型中所有用到的算子统计

        :param funcs:
        :return:
        """
        self.totalization(operand=self.used_fuc_dict, func_id=str(funcs))

    def update_api_thd(self):
        """
        记录所有预热阶段算子最终的阈值
        """
        self.api_thd = config.api_thd

    def one_step_used_func_dict_statistic(self, func_id: str):
        """
        一个step调用的算子数量统计
        """
        self.totalization(operand=self.one_step_used_func_dict, func_id=func_id)

    def func_no_preheat_list_statistic(self) -> list:
        """
        未被预热的算子统计
        """
        preheated = self.one_step_used_func_dict.keys()
        no_preheat: list = []
        for func_id in config.test_apis:
            if func_id not in preheated:
                no_preheat.append(func_id)
        self.func_no_preheat_list = no_preheat
        return no_preheat

    def save_to_file(self):
        """
        将数据写入文件
        :return
        """
        api_used_statistic_file: Path = config.statistic_dir.joinpath('api_used_statistic.json')
        os.makedirs(api_used_statistic_file.parent, exist_ok=True)
        try:
            with os.fdopen(os.open(api_used_statistic_file, Constant.FILE_FLAGS, Constant.FILE_MODES), 'w') as file:
                json.dump(self.__dict__, file, indent=2)
        except Exception as e:
            logger.error(e)


api_used_statistic = ApiUsed()
