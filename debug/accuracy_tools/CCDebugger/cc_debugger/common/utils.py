#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
import math
import os
import stat
import csv
import pickle
import sys
import tempfile
import traceback
from pathlib import Path
from typing import List, Tuple, Any, Dict
import torch
from loguru import logger
from torch import Tensor
from torch._C import _VariableFunctions as torchCFunctions
from cc_debugger.common.compare import data_compare_tensor
from cc_debugger.core.config import base_settings
from cc_debugger.core.const import ThdConfig, Constant, CommonThd
from cc_debugger.core.enums import NormType, ModeType, FuzzThreshold


def load_file(file: Path):
    if not file.exists():
        raise FileNotFoundError(f"{file} is not exist")
    data = None
    if file.suffix == ".pt":
        data = torch.load(file)
    elif file.suffix == ".p" or file.suffix == ".pickle":
        with open(file, 'rb') as f:
            data = pickle.load(f)
    return data


def accept_store_temp(temp_dir, file_list: List) -> List[Path]:
    """
    use temp dir to store the upload files
    :return:
    """
    file_path_list = []
    for index, file in enumerate(file_list):
        logger.debug(file)
        _file = Path(temp_dir).joinpath(f"{index}_{file.filename}").resolve()
        with os.fdopen(os.open(_file, Constant.FILE_FLAGS, Constant.FILE_MODES), 'wb') as fw:
            fw.write(file.file.read())
        file_path_list.append(_file)
    return file_path_list


def store_temp_file(data) -> str:
    with tempfile.NamedTemporaryFile(delete=False) as f:
        pickle.dump(data, f, protocol=4)
        return f.name


def convert_tensor_to_device(tensor_obj, device: str = "cpu") -> Any:
    """
    if is tensor sequence, convert to device, else return self
    :param tensor_obj:
    :param device:
    :param tensor_type:
    :return:
    """
    if isinstance(tensor_obj, torch.Tensor):
        if device == "cpu" and (tensor_obj.dtype == torch.float16 or tensor_obj.dtype == torch.bfloat16):
            return tensor_obj.detach().to(torch.float32).to(device)
        return tensor_obj.detach().to(device)
    if isinstance(tensor_obj, dict):
        return {k: convert_tensor_to_device(v, device) for k, v in tensor_obj.items()}
    if isinstance(tensor_obj, (tuple, list)):
        return type(tensor_obj)([convert_tensor_to_device(v, device) for v in tensor_obj])
    return tensor_obj


def compare_seq(npu_output, other_output) -> bool:
    if isinstance(npu_output, torch.Tensor):
        cpu_output = other_output.to(npu_output.dtype).to(npu_output.device)
        return data_compare_tensor(npu_output.detach(), cpu_output.detach())
    if isinstance(npu_output, dict):
        if (len(npu_output) != len(other_output) or
                any(not compare_seq(v, other_output.get(k)) for k, v in npu_output.items())):
            return False
        return True
    if isinstance(npu_output, (tuple, list)):
        if (len(npu_output) != len(other_output) or
                any(not compare_seq(v, other_output[i]) for i, v in enumerate(npu_output))):
            return False
        return True
    if isinstance(npu_output, float):
        return math.isclose(npu_output, other_output)
    return npu_output == other_output


class Tools:

    @staticmethod
    def is_add_noise(v: torch.Tensor, func_id: str) -> bool:
        """
        判断是否需要添加扰动

        :param func_id: torch api 名称
        :param v: 装饰器原输入
        :return:
        """
        if v.numel() == 0 or not torch.is_floating_point(v):
            logger.warning('[{}] Unsupported tensor types. Cancel adding noise.', func_id)
            return False
        # 如果inputs的最大值小于对应的精度最小值，则不添加扰动，例如float32下，tensor中最大值若小于1e-8，则不添加扰动
        abs_tol = ThdConfig.ABS_TOL_VALUE_DICT.get(v.dtype) if hasattr(v,
                                                                       'dtype') else ThdConfig.NOISE_INPUT_LOWER_BOUND
        try:
            max_val = torchCFunctions.max(torchCFunctions.abs(v)).item()
        except Exception as e:
            logger.error(e)
            max_val = torchCFunctions.max(torchCFunctions.abs(v.to(torch.float32))).item()
        if max_val < abs_tol:
            logger.warning('[{}] Maximum value is less than the corresponding precision minimum. Cancel fuzz.', func_id)
            return False
        return True

    @staticmethod
    def to_half(v: Tensor, result: Tensor, func_id: str) -> Tensor:
        """
        精度转为half类型

        :param func_id:
        :param v:
        :param result:
        :return:
        """
        if v.dtype == torch.float16:
            result = result.half()
            logger.debug('[{}] To half.', func_id)
        return result

    @staticmethod
    def is_float(inputs: torch.Tensor) -> bool:
        """
        判断tensor是否是浮点类型

        :param inputs:
        :return: True: 是浮点类型, False: 不是浮点类型
        """
        logger.debug('Input type: {}.', inputs.dtype)
        return torch.is_floating_point(inputs)

    @staticmethod
    def is_iterable(v: object) -> bool:
        """
        判断是否是可迭代对象（List, Tuple）

        :param v:
        :return: True: 是, False: 否
        """
        logger.debug('Input type: {}', type(v))
        return isinstance(v, (List, Tuple, Dict))

    @staticmethod
    def base_calculate(origin_output, fuzz_output):
        """
        输出对比预处理
        1、如果输入含有dim属性，则输出是一个values,indices的元组，此时只比较values值
        2、将原始输出类型转成为扰动后输出类型（主要是提精度时，采用高精度进行对比）
        3、根据dtype获取极小值的阈值abs_tol
        :param origin_output: 原始输出
        :param fuzz_output: 扰动后输出
        :return :
        """
        # 如果输入含有dim属性，则输出是一个values,indices的元组(torch.return_types)，此时只比较values值
        if isinstance(origin_output, tuple) and hasattr(origin_output, "values") and hasattr(origin_output, "indices"):
            origin_output = origin_output.values
            fuzz_output = fuzz_output.values
        # 根据dtype获取极小值的阈值abs_tol
        if hasattr(origin_output, 'dtype'):
            abs_tol = ThdConfig.ABS_TOL_VALUE_DICT.get(fuzz_output.dtype)
        else:
            abs_tol = FuzzThreshold.F32_THD.value
        return origin_output.to(fuzz_output.dtype), fuzz_output, abs_tol

    @staticmethod
    def get_ratio_from_specific_norm(origin_output, fuzz_output, norm_type, abs_tol):
        """
        根据指定范数获取对应的ratio
        :param origin_output: 原始输出
        :param fuzz_output: 扰动后输出
        :param norm_type: 范数类型
        :param abs_tol: 判定极小值的阈值
        """
        if norm_type == NormType.ENDLESS_NORM:
            return Tools.get_endless_norm(origin_output, fuzz_output, abs_tol)
        return ThdConfig.COMP_CONSISTENT

    @staticmethod
    def convert_overflow_ratio_to_consistent(ratio):
        if math.isnan(ratio) or math.isinf(ratio):
            return ThdConfig.COMP_CONSISTENT
        return ratio

    @staticmethod
    def get_endless_norm(origin_output, fuzz_output, abs_tol):
        """
        求origin_output和fuzz_output的第三范数
        :param origin_output: 原始输出
        :param fuzz_output: 扰动后输出
        :param abs_tol: 判断极小值的阈值
        """
        m = torchCFunctions.ones(origin_output.shape).to(dtype=origin_output.dtype).to(origin_output.device)
        try:
            ratio_tensor1 = torchCFunctions.where(torchCFunctions.abs(fuzz_output) > abs_tol,
                                                  torchCFunctions.div(origin_output, fuzz_output), m)
            ratio_tensor2 = torchCFunctions.where(torchCFunctions.abs(origin_output) > abs_tol,
                                                  torchCFunctions.div(fuzz_output, origin_output), m)
        except Exception as e:
            logger.error(e)
            ratio_tensor1 = torchCFunctions.where(torchCFunctions.abs(fuzz_output.to(torch.float32)) > abs_tol,
                                                  torchCFunctions.div(origin_output.to(torch.float32),
                                                                      fuzz_output.to(torch.float32)), m)
            ratio_tensor2 = torchCFunctions.where(torchCFunctions.abs(origin_output.to(torch.float32)) > abs_tol,
                                                  torchCFunctions.div(fuzz_output.to(torch.float32),
                                                                      origin_output.to(torch.float32)), m)
        norm1 = Tools.convert_overflow_ratio_to_consistent(torchCFunctions.max(ratio_tensor1).item())
        norm2 = Tools.convert_overflow_ratio_to_consistent(torchCFunctions.max(ratio_tensor2).item())
        norm3 = Tools.convert_overflow_ratio_to_consistent(torchCFunctions.min(ratio_tensor1).item())
        logger.debug("norm1: {norm1}, norm2: {norm2}, norm3: {norm3}", norm1, norm2, norm3)
        if norm3 < 0:
            # 符号翻转
            ratio = ThdConfig.SYMBOL_FLIPPING
        else:
            ratio = max(norm1, norm2)
        return ratio

    @staticmethod
    def ratio_calculate(origin_output, fuzz_output, norm_type: NormType) -> float:
        """
        ratio计算

        :param origin_output:
        :param fuzz_output:
        :param norm_type: 范数类型
        :return: tau数据值
        """
        try:
            origin_output, fuzz_output, abs_tol = Tools.base_calculate(origin_output, fuzz_output)
        except Exception as e:
            logger.error('When computing ratio, y1 or y2 dtype is not supported {}', e)
            return ThdConfig.COMP_CONSISTENT
        # 减少运算次数
        # 作小调整，abs开根号
        if base_settings.mode == ModeType.FORWARD.value:
            abs_tol = abs_tol ** 0.5
        else:
            abs_tol = ThdConfig.BACKWARD_OUTPUT_LOWER_BOUND
        return Tools.get_ratio_from_specific_norm(origin_output, fuzz_output, norm_type, abs_tol)

    @staticmethod
    def all_ratio_calculate(origin_output, fuzz_output) -> list:
        """
        计算2个ratio
        :param origin_output:
        :param fuzz_output:
        :return:
        """
        if isinstance(origin_output, torch.Tensor):
            return [Tools.ratio_calculate(origin_output, fuzz_output, norm_type=NormType.ENDLESS_NORM)]
        if isinstance(origin_output, (list, tuple)):
            ratios = list()
            for i, origin_item in enumerate(origin_output):
                if isinstance(origin_item, torch.Tensor):
                    ratio = Tools.ratio_calculate(origin_item, fuzz_output[i], norm_type=NormType.ENDLESS_NORM)
                else:
                    ratio = origin_item / fuzz_output[i]
                ratios.append(ratio)
            return ratios
        return [origin_output / fuzz_output]

    @staticmethod
    def is_stack_full(func_id: str) -> bool:
        """
        对装饰器递归深度加上限制

        :return:
        """
        # 判断是否开启递归fuzz扰动
        if base_settings.recursive_fuzz:
            return False
        is_over = Tools.is_stack_over_max_repeats(CommonThd.STACK_MAX_REPEATS, Constant.WRAPPER_NAME)

        return is_over

    @staticmethod
    def is_stack_over_max_repeats(max_repeats: int = 1, func_name: str = Constant.WRAPPER_NAME) -> bool:
        nested_depth = max_repeats
        frame = sys._getframe(1)
        while frame:
            if frame.f_code.co_name == func_name:
                nested_depth -= 1
                if nested_depth < 0:
                    return True
            frame = frame.f_back
        return False

    @staticmethod
    def get_first_tensor(tensor_seq: Any):
        """
        返回变量的dtype（如果是张量列表，则返回第一个张量的dtype)
        """
        if isinstance(tensor_seq, torch.Tensor):
            return tensor_seq
        if isinstance(tensor_seq, (list, tuple)):
            for i in tensor_seq:
                if isinstance(i, torch.Tensor):
                    return i
        log_info = f'This variable is not a tensor sequence: {type(tensor_seq)}'
        logger.error(log_info)
        raise RuntimeError(log_info)

    @staticmethod
    def get_function_names():
        stack = traceback.extract_stack()
        function_names = set()
        for frame in stack:
            function_names.add(frame.name)
        return function_names

    @staticmethod
    def convert_fuzz_output_to_origin_output(origin_output, fuzzed_output):
        """
        if is tensor sequence, convert to device, else return self
        :param origin_output:
        :param fuzzed_output:
        :return:
        """
        if isinstance(origin_output, torch.Tensor):
            origin_output.data = fuzzed_output.to(origin_output.dtype).to(origin_output.device)
            return origin_output
        if isinstance(origin_output, dict):
            output = dict()
            for k, v in origin_output.items():
                output[k] = Tools.convert_fuzz_output_to_origin_output(v, fuzzed_output[k])
            return output
        if isinstance(origin_output, (tuple, list)):
            result = list()
            for i, v in enumerate(origin_output):
                result.append(Tools.convert_fuzz_output_to_origin_output(v, fuzzed_output[i]))
            return type(origin_output)(result)
        return origin_output

    @staticmethod
    def check_output_type(output) -> bool:
        """
        校验输出类型
        """
        if isinstance(output, torch.Tensor) and Tools.is_float(output):
            return True
        if isinstance(output, (list, tuple)):
            for i in output:
                if isinstance(i, torch.Tensor) and Tools.is_float(i):
                    return True
        return False

    @staticmethod
    def write_data_to_csv(result: list, result_header: Tuple, file_name: str):
        if len(result) == 0:
            return
        flags = os.O_WRONLY | os.O_CREAT
        modes = Constant.FILE_MODES
        is_exists = os.path.exists(file_name)
        with os.fdopen(os.open(file_name, flags, modes), 'a+' if is_exists else 'w', newline='') as csvfile:
            spawnwriter = csv.writer(csvfile)
            if not is_exists:
                spawnwriter.writerow(result_header)
            spawnwriter.writerows(result)