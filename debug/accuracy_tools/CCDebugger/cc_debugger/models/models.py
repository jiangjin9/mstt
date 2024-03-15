#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Optional, Any, Tuple, Dict, Callable
from pydantic import BaseModel
from cc_debugger.core.enums import TensorFloatType, CCDMode


class NormResult(BaseModel):
    """

    """

    bfloat16: Optional[float] = None
    float16: Optional[float] = None
    float32: Optional[float] = None
    float64: Optional[float] = None

    def set_value(self, norm: float, intput_type: TensorFloatType):
        self.__setattr__(name=intput_type.value, value=norm)

    def get_value(self, intput_type: TensorFloatType) -> float:
        return getattr(self, intput_type.value)


class TauResult(BaseModel):
    """
    tau结果类

    """

    one_norm: Optional[NormResult] = None
    two_norm: Optional[NormResult] = None
    endless_norm: Optional[NormResult] = None


class Taus(BaseModel):
    """
    三个范数

    """
    # 一范数
    tau_one: float = 0.0
    # 二范数
    tau_two: float = 0.0
    # 无穷范数
    tau_endless: float = 0.0


class FuncResult(BaseModel):
    """
    被插桩函数的返回值

    """
    # 无扰动值得到的输出 （未加扰动的输入）（输入到待测函数后的输出）
    result_original: Optional[Any] = None
    # 添加扰动得到的输出 （扰动后的输入）（输入到待测函数后的输出）
    result_fuzzed: Optional[Any] = None


class HandlerParams(BaseModel):
    """
    参数集合体

    """
    func_id: Optional[str] = None
    args: Optional[Tuple] = None
    kwargs: Optional[Dict] = None
    index: Optional[int] = None
    func_result: Optional[FuncResult] = None
    input_type: Optional[TensorFloatType] = None
    origin_func: Optional[Callable] = None
    fuzzed_value: Optional[Any] = None
    device: Optional[CCDMode] = None


class FuzzResult(BaseModel):
    """

    """
    id: Optional[str] = None
    fuzz_mean_error: Optional[Any] = None
    fuzz_max_error: Optional[Any] = None
    fuzz_max_error_instance: Optional[Any] = None
    args: Optional[Any] = None
    kwargs: Optional[Any] = None
    result_original: Optional[Any] = None
    result_fuzzed: Optional[Any] = None
    tau_dict: Optional[Any] = None
