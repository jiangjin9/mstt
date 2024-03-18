# !/usr/bin/python3.7
# -*- coding: utf-8 -*-
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
from typing import Tuple

import numpy as np
import pandas as pd
import torch
from loguru import logger
from numpy import ndarray
from torch import Tensor
from torch._C import _VariableFunctions as torchCFunctions


class CommonField:
    INDEX: str = "index"
    MIN_: str = "min"
    MAX_: str = "max"
    MEAN_: str = "mean"
    COUNT: str = "count"
    INPUT: str = "input"
    TARGET: str = "target"


class PrecisionConfig:
    THD_TENSOR = {
        torch.float64: (0.0001, 0.0001),
        torch.float32: (0.0001, 0.0001),
        torch.float16: (0.001, 0.001),
        torch.bfloat16: (0.001, 0.001)
    }
    THD_NUMPY = {
        "float32": (0.0001, 0.0001),
        "float16": (0.001, 0.001)
    }
    MAX_DIFF_HD = 0.1
    DISPLAY_NUM = 10
    MAX_ERROR_IDX = 10000000


class TensorCompare:
    def __init__(self, expect_data: Tensor, real_data: Tensor, diff_thd=0.001, pct_thd=0.001):
        self.expect_data = expect_data
        self.real_data = real_data

        self.r_diff = None
        self.df = None

        self.diff_thd = diff_thd
        self.pct_thd = pct_thd

    @staticmethod
    def replace_overflow(tensor: Tensor):
        # Replace the overflow data with the minimum or maximum value
        if torch.is_floating_point(tensor):
            tensor.clamp_(min=torch.finfo(tensor.dtype).min, max=torch.finfo(tensor.dtype).max)
        else:
            tensor.clamp_(min=torch.iinfo(tensor.dtype).min, max=torch.iinfo(tensor.dtype).max)

    @staticmethod
    def compare_equal(expect_tensor: Tensor, real_tensor: Tensor) -> bool:
        """
        for not float tensors, compare directly
        :param expect_tensor:
        :param real_tensor:
        :return:
        """
        if torch.is_floating_point(expect_tensor):
            logger.warning("It's not advised to directly use eq to compare {}", expect_tensor.dtype)

        return torchCFunctions.equal(expect_tensor, real_tensor)

    def data_pre_check(self) -> Tuple[bool, bool]:
        """
        pre compare two data, such as size, overflow and others
        :return: need next check? pass the check?
        """
        if self.real_data.shape != self.expect_data.shape:
            logger.error("The shape is not equal: {} {}", self.real_data.shape, self.expect_data.shape)
            return False, False

        if self.real_data.numel() == 0 and self.expect_data.numel() == 0:
            logger.warning('The tensor is empty, so pass')
            return False, True

        overflows_count = torchCFunctions.sum(torchCFunctions.isinf(self.expect_data)) + \
                          torchCFunctions.sum(torchCFunctions.isnan(self.expect_data))
        if overflows_count > 0:
            logger.warning('Overflow, num:{}/{}', overflows_count, self.real_data.numel())
            if overflows_count == self.real_data.numel():
                return False, self._compare_overflow()
            logger.warning('Replace overflow point by max or min')
            self.replace_overflow(self.expect_data)
            self.replace_overflow(self.real_data)
        return True, False

    def compare_tensor(self) -> bool:
        self.expect_data = self.expect_data.flatten()
        self.real_data = self.real_data.flatten()

        self.r_diff = self._cal_relative_diff_tensor(self.expect_data, self.real_data)
        # A single-point function is abnormal
        diff_index = torchCFunctions.where(self.r_diff > PrecisionConfig.MAX_DIFF_HD, 1, 0)
        if torchCFunctions.sum(diff_index) > 0:
            logger.error('Single point r_diff > {}, total num: {}/{}', PrecisionConfig.MAX_DIFF_HD,
                         torchCFunctions.sum(diff_index), self.real_data.numel())
            self._display_diff_df(diff_index)
            return False
        # Double thousand or double ten thousand
        diff_index = torchCFunctions.where(self.r_diff < self.pct_thd, 0, 1)
        second_threshold = torchCFunctions.sum(diff_index) / self.real_data.numel()
        if second_threshold > self.pct_thd:
            logger.error("Total r_diff percentage: [{}] > [{}]", second_threshold, self.pct_thd)
            self._display_diff_df(diff_index)
            return False
        return True

    def _compare_overflow(self) -> bool:
        is_nan_expect = torchCFunctions.isnan(self.expect_data)
        is_nan_real = torchCFunctions.isnan(self.real_data)
        is_nan_equal = torchCFunctions.all(is_nan_real == is_nan_expect).item()

        is_inf_expect = torchCFunctions.isinf(self.expect_data)
        is_inf_real = torchCFunctions.isinf(self.real_data)
        is_inf_equal = torchCFunctions.all(is_inf_real == is_inf_expect).item()

        return is_inf_equal and is_nan_equal

    def _display_diff_df(self, diff_index: Tensor):
        """
        print the top relative difference lines
        :param diff_index: the result of torch where
        :return:
        """

        self.df = pd.DataFrame(columns=[CommonField.INDEX, 'ExpectOut', 'RealOut', 'FpDiff', 'RateDiff'])
        fp = torchCFunctions.abs(torchCFunctions.subtract(self.real_data, self.expect_data))
        indices = torchCFunctions.where(diff_index > 0)[0]
        display_num = len(indices) if len(indices) < PrecisionConfig.DISPLAY_NUM else PrecisionConfig.DISPLAY_NUM
        for i in range(display_num):
            index = indices[i]
            self.df.loc[i] = [
                index.item(), self.expect_data[index].item(), self.real_data[index].item(), fp[index].item(),
                self.r_diff[index].item()
            ]
        self.df[CommonField.INDEX] = self.df[CommonField.INDEX].astype(int)

        logger.error("Failed:\n{}", self.df)

    def _cal_relative_diff_tensor(self, expect_data, real_data):
        """
        calculate the relative difference of two flattened tensor.
        If the difference is less than the threshold,
        the absolute difference is used.
        Otherwise, the relative difference is used.

        :param expect_data: expect data to float
        :param real_data: real data to float
        :return: the relative difference
        """
        a = torchCFunctions.abs(real_data - expect_data)
        b1 = torchCFunctions.maximum(torchCFunctions.abs(real_data), torchCFunctions.abs(expect_data))
        # avoid div zero exception
        b = torchCFunctions.add(b1, 10e-10)
        # if absolute diff < 0.001, use absolute diff, otherwise use relative diff
        result = torchCFunctions.where(a < self.diff_thd, a, a / b)
        return result


def data_compare_tensor(expect_tensor: Tensor, real_tensor: Tensor) -> bool:
    """
    compare the precision of two tensor
    :return:
    """
    if not torch.is_floating_point(expect_tensor):
        return TensorCompare.compare_equal(expect_tensor, real_tensor)
    try:
        thd = PrecisionConfig.THD_TENSOR[expect_tensor.dtype]
        tc = TensorCompare(expect_tensor, real_tensor, *thd)
    except KeyError:
        logger.warning("{} not in threshold settings, use default thd value", real_tensor.dtype)
        tc = TensorCompare(expect_tensor, real_tensor)
    next_check_flag, res = tc.data_pre_check()
    if next_check_flag:
        return tc.compare_tensor()
    return res


def cal_relative_diff_np(real_data, expect_data, diff_thd):
    a = np.abs(np.subtract(real_data, expect_data))
    b1 = np.maximum(np.abs(real_data), (np.abs(expect_data)))
    b2 = float((1.0 / (1 << 14)) / diff_thd)
    b = np.add(np.maximum(b1, b2), 10e-10)
    result = np.where(a < diff_thd, a, a / b)
    return result


def data_compare_np(npu_output, cpu_output, diff_thd=0.001, pct_thd=0.001, max_diff_hd=0.1) -> bool:
    max_error_idx = 10000000
    real_data = npu_output.flatten()
    data_comp = cpu_output.flatten()
    if real_data.size == 0 and real_data.size == data_comp.size:
        logger.info('The npu_output is [],and it is same as bm_output, the result of data_compare is \"Pass\"')
        return True
    start = 0
    end = real_data.size - 1
    if end < start:
        end = start
    max_error = 0
    if real_data.size != data_comp.size:
        logger.error('the size of npu output {} and run_api {} is not equal.', real_data.size, data_comp.size)
        return False

    overflows_count = data_comp[np.isinf(data_comp)].size + data_comp[np.isnan(data_comp)].size
    if overflows_count > 0:
        logger.warning('Overflow,size:{},benchmark_output:{}, {}',
                       overflows_count, data_comp[np.isinf(data_comp)][0:10], data_comp[np.isnan(data_comp)][0:10])

    split_count = int(end - start + 1) if end != start else 1
    logger.info('split_count:{}; max_diff_hd:{};', float(split_count), max_diff_hd)

    diff_abs = np.abs(np.subtract(real_data.astype(np.float32), data_comp.astype(np.float32)))

    diff_index = np.where(diff_abs > 0)
    rdiff = cal_relative_diff_np(real_data[diff_index].astype(np.float32),
                                 data_comp[diff_index].astype(np.float32),
                                 diff_thd)
    err_diff = rdiff[rdiff > diff_thd]
    fulfill_percent = float(split_count - err_diff.size) / float(split_count) * 100.0

    pct_thd = (1 - pct_thd) * 100.0
    result = True if (fulfill_percent >= pct_thd) else False
    if len(err_diff) > 0:
        max_error = max(err_diff[0:max_error_idx])
        if max_error >= max_diff_hd:
            result = False

    if len(err_diff) > 0:
        logger.error('Max-RelativeError is: {}. Threshold is: {}.', max_error, max_diff_hd)
    return result


def data_compare_numpy(expect_numpy: ndarray, real_numpy: ndarray) -> bool:
    if not np.issubdtype(expect_numpy.dtype, np.floating):
        return np.array_equal(expect_numpy, real_numpy)
    try:
        thd = PrecisionConfig.THD_NUMPY[str(expect_numpy.dtype)]
        return data_compare_np(expect_numpy, real_numpy, *thd, PrecisionConfig.MAX_DIFF_HD)
    except KeyError:
        logger.warning("{} is not in thd settings, use default", expect_numpy.dtype)
        return data_compare_np(expect_numpy, real_numpy)
