# !/usr/bin/python3.7
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Dict
try:
    import torch_npu
except ImportError:
    pass
import torch
from loguru import logger
from torch import nn
from cc_debugger.core.const import Constant
from cc_debugger.run_api.run_base import RemoteRun
from cc_debugger.decorator.common import CommonField
from cc_debugger.core.enums import HandlerType, CCDMode, InputKey, Apis
from cc_debugger.core.config import base_settings
from cc_debugger.core.exceptions import UnsupportedTypeException
from cc_debugger.common.utils import Tools, convert_tensor_to_device
from cc_debugger.layers.fuzz_layer import FuzzLayer
from cc_debugger.statistics.api_used import api_used_statistic
from cc_debugger.result_handlers.handler_factory import BackwardHandlerFactory


class CustomHookModule(nn.Module):
    """
    Use the hook pair to add perturbations in reverse and compare the gradients before and after the perturbations
    """

    def __init__(self, api_name, func, is_preheat, handle_device):
        super().__init__()
        self.api_name = api_name
        self.origin_func = func
        self.register_backward_hook(self.backward_hook)
        self.register_forward_pre_hook(self.forward_hook)
        self.backward_input = None
        self.args = tuple()
        self.kwargs = dict()
        self.ccd_grad_input: Dict = dict()
        self.origin_grad_input = None
        self.is_compare = True
        self.need_grad_flag = list()
        self.is_preheat = is_preheat
        self.handle_device = handle_device

    def get_vjp_input(self):
        _input = []
        for v in self.backward_input:
            if isinstance(v, dict) and CommonField.FUZZ_TENSOR in v.keys():
                _input.append(torch.tensor(v.get(CommonField.FUZZ_TENSOR).data,
                                           dtype=v.get(CommonField.FUZZ_TENSOR).dtype,
                                           device=v.get(CommonField.DEVICE),
                                           requires_grad=v.get(CommonField.REQUIRES_GRAD)))
            else:
                _input.append(v)

        _inner_args_tmp = []
        need_grad_tensors = []
        for _i, _v in enumerate(_input):
            if torch.is_tensor(_v) and _v.requires_grad:
                _inner_args_tmp.append(CommonField.MY_HOLD_PLACE)
                need_grad_tensors.append(_v)
                self.need_grad_flag.append(True)
                logger.debug('my hold place index{} {}', _i, _v.shape)
            else:
                self.need_grad_flag.append(False)
                _inner_args_tmp.append(_v)
        _inner_args = tuple(_inner_args_tmp)
        return need_grad_tensors, _inner_args

    def get_grad_input_from_vjp(self, need_grad_tensors, grad_output, inner_args, device=None):
        """
        根据vjp计算grad
        :param need_grad_tensors: 需要求grad的输入
        :param grad_output:
        :param inner_args
        :param device
        """

        def my_func(*x):
            _real_input = []
            i1 = 0
            dtype = Tools.get_first_tensor(x).dtype
            for v in inner_args:
                if v == CommonField.MY_HOLD_PLACE:
                    _real_input.append(x[i1])
                    i1 += 1
                elif isinstance(v, torch.Tensor):
                    _real_input.append(v.to(dtype))
                else:
                    _real_input.append(v)
            kwargs = self.kwargs
            if device == CCDMode.CPU:
                kwargs = convert_tensor_to_device(self.kwargs)
                _real_input = convert_tensor_to_device(_real_input)
            return self.origin_func(*_real_input, **kwargs)

        _, grad_input = torch.autograd.functional.vjp(my_func, tuple(need_grad_tensors), grad_output)
        return grad_input

    def get_fuzzed_grad_input(self, grad_output, need_grad_tensors, inner_args):
        """
        获取npu扰动后的grad_input
        """
        fuzz_layer = FuzzLayer(func_id=self.api_name)
        # 得到加了扰动之后的值
        is_added, fuzzed_need_grad_tensors = fuzz_layer(need_grad_tensors)
        # 未加扰动的输入直接执行原函数返回
        if not is_added:
            api_used_statistic.not_added_statistic(func_id=self.api_name)
            raise UnsupportedTypeException()
        new_grad_input = self.get_grad_input_from_vjp(tuple(fuzzed_need_grad_tensors), grad_output, inner_args)
        self.ccd_grad_input[CCDMode.NPU] = tuple([v.cpu() for v in new_grad_input])
        logger.debug('new grad input num {}', len(self.ccd_grad_input))

    def get_cpu_grad_input(self, grad_output, need_grad_tensors, inner_args):
        """
        获取cpu或者npu的grad_input
        """
        need_grad_tensors = convert_tensor_to_device(need_grad_tensors)
        grad_output = convert_tensor_to_device(grad_output)
        inner_args = convert_tensor_to_device(inner_args)
        self.ccd_grad_input[CCDMode.CPU] = self.get_grad_input_from_vjp(tuple(need_grad_tensors),
                                                                        grad_output, inner_args)

    def get_gpu_grad_input(self, grad_output):
        """
        获取gpu的grad_input
        """
        req_data: Dict = {
            InputKey.ARGS.value: convert_tensor_to_device(self.args),
            InputKey.GRAD.value: convert_tensor_to_device(grad_output),
            InputKey.NEED_GRAD.value: self.need_grad_flag
        }
        result = RemoteRun.run_remote_result(self.api_name, req_data, Apis.API_AUTOGRAD.value)
        self.ccd_grad_input[CCDMode.GPU] = result

    def deal_fuzzed_and_original_result(self, device, original_grad, fuzzed_grad, index, handler_type):
        """
        处理扰动前后算子的结果(check/relative)
        :param device: 设备
        :param original_grad: 算子原始梯度
        :param fuzzed_grad: 扰动后梯度
        :param index: 输入的下标
        :param handler_type
        """
        cls = BackwardHandlerFactory(which=handler_type).create()
        handler = cls(self.api_name, self.ccd_grad_input.get(CCDMode.CPU), device, self.args)
        try:
            is_consistent = handler.handle(original_grad, fuzzed_grad, index, save_flag=False)
            if not is_consistent:
                self.is_compare = False
                for i, origin_grad in enumerate(self.origin_grad_input):
                    fuzz_grad = self.ccd_grad_input.get(device)[i].to(origin_grad.device)
                    result = handler.handle(origin_grad, fuzz_grad, i, save_flag=True)
                    logger.debug("{} enter compare two vjp, index {} compare_result: {}", self.api_name, i, result)
            logger.debug('new grad shape {}', fuzzed_grad.shape)
        except Exception as e:
            logger.error("[{}] compare failed: {}", self.api_name, e)

    def calculate_grad_input(self, grad_output, need_grad_tensors, inner_args):
        """
        根据base_settings.ccd_mode选择是否获取对应设备的grad_input
        """
        for device in self.handle_device:
            if device == CCDMode.NPU:
                self.get_fuzzed_grad_input(grad_output, need_grad_tensors, inner_args)
                continue
            if device == CCDMode.CPU:
                self.get_cpu_grad_input(grad_output, need_grad_tensors, inner_args)
                continue
            if device == CCDMode.GPU:
                self.get_gpu_grad_input(grad_output)
        if self.is_preheat and CCDMode.CPU not in self.handle_device:
            self.get_cpu_grad_input(grad_output, need_grad_tensors, inner_args)

    def deal_all_ccd_mode_result(self, original_grad, new_grad_index, index):
        """
        根据base_settings.ccd_mode选择比较对应设备的grad_input
        """
        for device in self.handle_device:
            handler_type = base_settings.handler_type
            if device == CCDMode.NPU and self.is_preheat:
                handler_type = HandlerType.PREHEAT
            if self.ccd_grad_input.get(device) is None:
                logger.debug('Not Found new grads')
                continue
            try:
                with torch.no_grad():
                    fuzzed_grad = self.ccd_grad_input.get(device)[new_grad_index].to(original_grad.device)
            except IndexError:
                logger.error('Index out of range. index: {}, new grads num {}',
                             new_grad_index, len(self.ccd_grad_input))
                continue
            if original_grad.shape != fuzzed_grad.shape:
                logger.error('grad shape != new grad shape')
                continue
            self.deal_fuzzed_and_original_result(device, original_grad, fuzzed_grad, index, handler_type)

    def backward_hook(self, module, grad_input, grad_output):
        logger.debug('grad_input len {}', len(grad_input))

        logger.debug('grad_output len {} shape  {}', len(grad_output), grad_output[0].shape, )
        _new_grad_output = grad_output
        logger.debug('self.origin func backward hook {}', self.origin_func)
        try:
            need_grad_tensors, _inner_args = self.get_vjp_input()
            # 使用vjp获取原始grad_input
            origin_grad_input = self.get_grad_input_from_vjp(tuple(need_grad_tensors), _new_grad_output, _inner_args)
            self.origin_grad_input = tuple([v.cpu() for v in origin_grad_input])
            # 使用vjp获取扰动后的grad_input (gpu暂时不用vjp，调用temu的gpu远程服务)
            self.calculate_grad_input(_new_grad_output, tuple(need_grad_tensors), _inner_args)
            for _i, v in enumerate(grad_input):
                if hasattr(v, 'shape'):
                    logger.debug('grad input i {}, v {}, dtype {}', _i, v.shape, v.dtype)
                else:
                    logger.debug('grad input {}', v)
            if base_settings.handler_type != HandlerType.FIX:
                return grad_input
            for device in Constant.PRIORITY:
                if device in self.ccd_grad_input.keys():
                    return Tools.convert_fuzz_output_to_origin_output(grad_input, self.ccd_grad_input.get(device))
        except Exception as e:
            logger.error('[{}] Error: {}', self.api_name, e)
        return grad_input

    def forward(self, *args, **kwargs):
        logger.debug('forward origin func {}', self.origin_func)
        self.args = args
        self.kwargs = kwargs
        return self.origin_func(*args, **kwargs)

    def forward_hook(self, module, inputs):
        _input = []
        with torch.no_grad():
            for v in inputs:
                if torch.is_tensor(v):
                    _input.append({CommonField.DEVICE: v.device, CommonField.FUZZ_TENSOR: v.cpu(),
                                   CommonField.REQUIRES_GRAD: v.requires_grad})
                else:
                    _input.append(v)
            if base_settings.handler_type == HandlerType.CHECK:
                self.compare_model_and_vjp(inputs)
        self.backward_input = tuple(_input)

    def compare_model_and_vjp(self, inputs):
        _i = 0
        for j, v in enumerate(inputs):
            if torch.is_tensor(v) and v.requires_grad:
                def fuzz_tensor_grad(grad, new_grad_index=_i, input_index=j):
                    logger.debug('input index {}  requires_index {} grad shape {}', input_index,
                                 new_grad_index, grad.shape)
                    if not self.is_compare:
                        # 只要某个输入的grad和扰动的grad不一致，则直接对比两次vjp的结果，其余input的grad不再进行对比
                        return grad
                    try:
                        self.deal_all_ccd_mode_result(grad, new_grad_index, input_index)
                    except Exception as e:
                        logger.error(e)
                        return grad
                    return grad

                v.register_hook(fuzz_tensor_grad)
                _i += 1
