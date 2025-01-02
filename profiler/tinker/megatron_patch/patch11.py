# Copyright (c) 2025, Huawei Technologies Co., Ltd.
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

from functools import partial

import megatron
import modellink
from tinker.megatron_patch.arguments import parse_args_decorator, profile_args_wrapper
from tinker.megatron_patch.distributed import register_grad_ready_wrapper, start_grad_sync_wrapper


def patch():
    patch_init()
    patch_distributed()
    patch_micro_batch()


def patch_init():
    megatron.training.arguments.parse_args = profile_args_wrapper(megatron.training.arguments.parse_args)
    megatron.training.initialize.parse_args = profile_args_wrapper(megatron.training.initialize.parse_args)
    modellink.initialize.set_global_variables = partial(modellink.initialize.set_global_variables, build_tokenizer=False)
    megatron.training.arguments.parse_args = parse_args_decorator(megatron.training.arguments.parse_args)
    megatron.training.initialize.parse_args = parse_args_decorator(megatron.training.initialize.parse_args)


def patch_distributed():
    from megatron.core.distributed.param_and_grad_buffer import Bucket
    Bucket.register_grad_ready = register_grad_ready_wrapper(Bucket.register_grad_ready)
    Bucket.start_grad_sync = start_grad_sync_wrapper(Bucket.start_grad_sync)


def patch_micro_batch():
    from megatron.training import global_vars
    from tinker.megatron_patch import microbatches
    megatron.get_num_microbatches = microbatches.get_num_microbatches
    megatron.get_current_global_batch_size = microbatches.get_current_global_batch_size
    megatron.update_num_microbatches = microbatches.update_num_microbatches
    global_vars._build_num_microbatches_calculator = microbatches._build_num_microbatches_calculator


def silence_function(*args, **kwargs):
    pass
