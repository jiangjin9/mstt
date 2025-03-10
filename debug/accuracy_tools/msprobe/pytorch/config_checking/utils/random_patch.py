# Copyright (c) 2024-2024, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import logging
import random
import traceback
from functools import wraps

import numpy as np
import torch
from msprobe.pytorch.config_checking.utils.utils import config_checking_print


DEFAULT_RANDOM_LOG_PATH = './random_patch.log'


def __log_stack(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        stack = traceback.format_stack()
        msg = f"info: random function {func.__name__} called. Call stack:"
        for line in stack[:-1]:
            msg += '\n' + line.strip()
        logging.info(msg)
        return func(*args, **kwargs)

    return wrapper


def __check_torch_with_device(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'device' in kwargs:
            # 获取调用栈信息以确定文件和行号
            stack = traceback.extract_stack()
            caller = stack[-2]
            file_name = caller.filename
            line_number = caller.lineno
            logging.warning(f"Warning: torch function {func.__name__} called with device specified in {file_name} "
                            f"at line {line_number}.")
        return func(*args, **kwargs)
    return wrapper


def __track_func(func):
    return __log_stack(__check_torch_with_device(func))


def apply_patches():
    # init logging
    logging.basicConfig(filename=DEFAULT_RANDOM_LOG_PATH, level=logging.INFO)

    # Patch random module
    random.random = __track_func(random.random)
    random.randint = __track_func(random.randint)
    random.uniform = __track_func(random.uniform)
    random.choice = __track_func(random.choice)

    # Patch numpy.random module
    np.random.rand = __track_func(np.random.rand)
    np.random.randint = __track_func(np.random.randint)
    np.random.choice = __track_func(np.random.choice)
    np.random.normal = __track_func(np.random.normal)

    # Patch torch random functions
    torch.rand = __track_func(torch.rand)
    torch.randint = __track_func(torch.randint)
    torch.randn = __track_func(torch.randn)
    torch.rand_like = __track_func(torch.rand_like)
    torch.randint_like = __track_func(torch.randint_like)
    torch.randn_like = __track_func(torch.randn_like)
    torch.manual_seed = __track_func(torch.manual_seed)

    # Patch torch.Tensor random function
    torch.Tensor.exponential_ = __track_func(torch.Tensor.exponential_)

    config_checking_print(f"random patches saved to file: {DEFAULT_RANDOM_LOG_PATH}")
