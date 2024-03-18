#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
class UnsupportedTypeException(Exception):
    """
    类型不支持 异常

    """

    def __init__(self):
        super().__init__('Unsupported type.')


class OverflowException(Exception):
    def __init__(self):
        super().__init__('The operation result overflows.')
