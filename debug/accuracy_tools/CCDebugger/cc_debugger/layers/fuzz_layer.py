#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Optional, Iterable, Tuple, Any, Callable, Dict
import torch
import torch.nn as nn
from loguru import logger
from torch._C import _VariableFunctions as torchCFunctions
from cc_debugger.core.config import device_settings
from cc_debugger.core.const import ThdConfig, Constant
from cc_debugger.common.custom_iterable import CustomIterable
from cc_debugger.core.enums import TensorFloatType, PerturbationModeType, CCDMode
from cc_debugger.core.exceptions import UnsupportedTypeException
from cc_debugger.common.utils import Tools


class FuzzLayer(nn.Module):
    """
    用于添加扰动

    """

    def __init__(self, func_id: str, **kwargs):
        """
        保持shape的一致性

        :param kwargs:
        """
        super(FuzzLayer, self).__init__(**kwargs)
        # torch api 名称
        self.func_id: str = func_id
        # 扰动值
        self.perturbation_value: Optional[float] = None
        self.head: int = 0
        self.tail: int = -1

        # 输入的float类型
        self.input_type: Optional[TensorFloatType] = None
        self.is_fuzz: bool = False

    def forward(self, inputs) -> Tuple[bool, Any]:
        """
        添加扰动

        :param inputs: 原输入
        :return:
        """
        func_dict = {
            PerturbationModeType.ADD_NOISE: self._add_noise,
            PerturbationModeType.CHANGE_VALUE: self._change_value,
            PerturbationModeType.IMPROVE_PRECISION: self._improve_precision,
            PerturbationModeType.NO_CHANGE: self._no_change
        }
        logger.debug('[{}] Perturbation mode: {}', self.func_id, device_settings.get(CCDMode.NPU).pert_type)
        func: Callable = func_dict.get(device_settings.get(CCDMode.NPU).pert_type)
        return func(inputs)

    def _add_noise(self, inputs) -> Tuple[bool, Any]:
        """
        对输入添加噪声

        :param inputs:
        :return:
        """
        logger.debug('[{}] Perturbation Mode: add noise.', self.func_id)
        if torch.is_tensor(inputs):
            # 只对浮点数加扰动
            if not Tools.is_float(inputs):
                logger.warning('[{}] Inputs dtype: {}.', self.func_id, inputs.dtype)
                return False, inputs
            if not Tools.is_add_noise(v=inputs, func_id=self.func_id):
                return False, inputs
            self._set_perturbation_value(v=inputs)
            noise = self._get_noise(inputs)
            result = torchCFunctions.where(torchCFunctions.abs(inputs) > self.perturbation_value ** 0.5,
                                           noise + inputs, inputs)
            return True, Tools.to_half(v=inputs, result=result, func_id=self.func_id)
        elif Tools.is_iterable(inputs):
            is_added, inputs = self._deal_with_iterable(inputs)
            return is_added, inputs
        else:
            logger.error('[{}] Unsupported type. type: {}.', self.func_id, type(inputs))
            return False, inputs

    def _get_noise(self, v):
        """
        得到要添加的噪声值

        """
        dtype = v.dtype
        if hasattr(v, Constant.DEVICE):
            device = str(v.device)
            logger.debug('[{}] Input device: {}.', self.func_id, device)
            if device == Constant.META:
                noise = torchCFunctions.ones(v.shape, device=Constant.META, dtype=dtype) * self.perturbation_value
            else:
                noise = torchCFunctions.ones(v.shape, dtype=dtype).to(device) * self.perturbation_value
        else:
            logger.debug('[{}] Input device: cpu.', self.func_id)
            noise = torchCFunctions.ones(v.shape, dtype=dtype) * self.perturbation_value
        return noise

    def _add_noise_with_dict_tensor(self, key, value, custom_iterable: CustomIterable) -> bool:
        if not Tools.is_float(value):
            custom_iterable.add_pair(key, value)
            return False
        if not Tools.is_add_noise(v=value, func_id=self.func_id):
            custom_iterable.add_pair(key, value)
            return False
        self._set_perturbation_value(v=value)
        noise = self._get_noise(value)
        result = torchCFunctions.where(torchCFunctions.abs(value) > self.perturbation_value ** 0.5,
                                       noise + value, value)
        custom_iterable.add_pair(key, Tools.to_half(v=value, result=result, func_id=self.func_id))
        return True

    def _add_noise_with_list_tensor(self, value, custom_iterable: CustomIterable):
        if not Tools.is_float(value):
            custom_iterable.append(value)
            return False
        if not Tools.is_add_noise(v=value, func_id=self.func_id):
            custom_iterable.append(value)
            return False
        self._set_perturbation_value(v=value)
        noise = self._get_noise(value)
        result = torchCFunctions.where(torchCFunctions.abs(value) > self.perturbation_value ** 0.5,
                                       noise + value, value)
        custom_iterable.append(Tools.to_half(v=value, result=result, func_id=self.func_id))
        return True

    def _deal_with_iterable(self, t: Iterable) -> Tuple[bool, Any]:
        """
        处理可迭代对象

        :param t:
        :return:
        """
        custom_iterable = CustomIterable(iterable=t, func_id=self.func_id)
        if custom_iterable.container is None:
            logger.error('[{}] Deal with iterable failed. container is None. iterable type: {}', self.func_id, type(t))
            return False, t
        # 已经添加扰动次数 只针对第一个满足要求的tensor添加扰动
        disturbances_count = 0
        is_added = False
        for _, v in enumerate(t):
            if isinstance(t, Dict):
                key = v
                value = t[v]
                if Tools.is_iterable(value):
                    is_added, new_value = self._deal_with_iterable(value)
                    custom_iterable.add_pair(key, new_value)
                    continue
                elif torch.is_tensor(value):
                    is_added = self._add_noise_with_dict_tensor(key, value, custom_iterable)
                    disturbances_count += 1 if is_added else 0
                else:
                    custom_iterable.add_pair(key, value)
            elif disturbances_count == 0 and torch.is_tensor(v):
                is_added = self._add_noise_with_list_tensor(v, custom_iterable)
                disturbances_count += 1 if is_added else 0
            else:
                custom_iterable.append(v)
        return is_added, custom_iterable.get_container()

    def _set_perturbation_value(self, v: torch.Tensor):
        """
        根据不同类型的浮点数来确定不同位数的扰动值
        bfloat16: 1e-4 float16: 1e-6 float32: 1e-8 float64: 1e-16

        :param v:
        :return:
        """
        dtype_str = str(v.dtype)
        perturbation_value = ThdConfig.PERTURBATION_VALUE_DICT.get(v.dtype)
        if perturbation_value:
            self.perturbation_value = perturbation_value
            self.input_type = TensorFloatType(dtype_str.replace(Constant.TORCH_FLOAT_PREFIX, ''))
        else:
            raise UnsupportedTypeException()

    def _improve_tensor_precision(self, tensor_obj):
        if isinstance(tensor_obj, torch.Tensor) and torch.is_floating_point(tensor_obj) and \
                tensor_obj.dtype != torch.float64:
            self._set_improve_value(tensor_obj)
            # 精度变化：非float64精度则向上提升，float64不fuzz(float64->float32?)
            tensor_obj = self._change_dtype(tensor_obj)
            self.is_fuzz = True
            return tensor_obj
        if isinstance(tensor_obj, dict):
            return {k: self._improve_tensor_precision(v) for k, v in tensor_obj.items()}
        if isinstance(tensor_obj, (tuple, list)):
            return type(tensor_obj)([self._improve_tensor_precision(v) for v in tensor_obj])
        return tensor_obj

    def _improve_precision(self, inputs) -> Tuple[bool, Any]:
        """
        对输入提升精度
        """
        logger.debug('[{}] Perturbation Mode: improve precision.', self.func_id)
        fuzz_value = self._improve_tensor_precision(inputs)
        return self.is_fuzz, fuzz_value

    @staticmethod
    def _no_change(inputs) -> Tuple[bool, Any]:
        """
        :param inputs: 待扰动输入
        :return: 元组【是否被扰动，扰动后输入】
        """
        return True, inputs

    def _change_dtype(self, inputs):
        if hasattr(inputs, 'device'):
            device = inputs.device
            if device == "meta":
                fi = inputs.to(device="meta", dtype=self.perturbation_value)
            else:
                fi = inputs.to(dtype=self.perturbation_value).to(device)
        else:
            fi = inputs.to(dtype=self.perturbation_value)
        return fi

    def _set_improve_value(self, inputs):
        if str(inputs.dtype) == "torch.float32":
            self.perturbation_value = torch.float64
        if str(inputs.dtype) == "torch.float16":
            self.perturbation_value = torch.float32
        if str(inputs.dtype) == "torch.bfloat16":
            self.perturbation_value = torch.float32

    def _change_value(self, inputs) -> Tuple[bool, Any]:
        """
        交换输入的首尾

        :param inputs:
        :return:
        """
        logger.info('[{}] Perturbation Mode: change value.', self.func_id)
        new_inputs = torch.clone(inputs)
        temp_first = torch.clone(new_inputs[self.head])
        temp_last = torch.clone(new_inputs[self.tail])
        if isinstance(inputs, (tuple, list)):
            new_inputs_temp = list(new_inputs)
            new_inputs_temp[self.head] = temp_last
            new_inputs_temp[self.tail] = temp_first
            return True, type(inputs)(new_inputs_temp)
        elif isinstance(inputs, torch.Tensor):
            new_inputs[self.head] = temp_last
            new_inputs[self.tail] = temp_first
            return True, new_inputs
        else:
            logger.error('[{}] Unsupported type. type: {}, value: {}', self.func_id, type(inputs), inputs)
            return False, inputs
