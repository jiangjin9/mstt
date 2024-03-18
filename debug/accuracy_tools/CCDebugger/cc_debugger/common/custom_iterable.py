#!/usr/bin/env python
# coding: utf-8
# Copyright (c) Huawei Technologies Co., Ltd. 2023-2024. All rights reserved.
"""
自定义可迭代对象

"""
from typing import Iterable, List, Set, Tuple, Dict

from loguru import logger

from cc_debugger.core.exceptions import UnsupportedTypeException


class CustomIterable:

    def __init__(self, iterable: Iterable, func_id: str):
        self.iterable: Iterable = iterable
        self.container = self._create()
        self.func_id: str = func_id

    def append(self, v: object):
        """
        添加元素

        :param v:
        :return:
        """
        if self.container is None:
            logger.error('[{}] CustomIterable container is null.', self.func_id)
            return
        if isinstance(self.container, List):
            self.container.append(v)
        elif isinstance(self.container, Set):
            self.container.add(v)
        else:
            logger.error('[{}] Unsupported types. type: {}.', self.func_id, self.container)
            return

    def add_pair(self, key, value):
        if self.container is None:
            logger.error('[{}] CustomIterable container is null.', self.func_id)
            return
        if isinstance(self.container, Dict):
            self.container[key] = value
        else:
            logger.error('[{}] Unsupported types. type: {}.', self.func_id, self.container)
            return

    def get_container(self):
        """
        获取容器

        :return:
        """
        if isinstance(self.iterable, Tuple):
            return tuple(self.container)
        else:
            return self.container

    def _create(self):
        """
        构建对应的容器

        :return:
        """
        if isinstance(self.iterable, (List, Tuple)):
            return list()
        elif isinstance(self.iterable, Dict):
            return {}
        else:
            logger.error('[{}] Unsupported types. type: {}.', self.func_id, self.iterable)
            raise UnsupportedTypeException()
