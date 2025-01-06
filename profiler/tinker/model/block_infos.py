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

import importlib
from dataclasses import dataclass
from typing import List, Optional, Type

import torch

from tinker.framework_adapter.modellink_adapter import get_block_adapter, ModelLinkAdapter
from tinker.model.block_adapter import BlockAdapter

block_adapter = importlib.import_module(f'tinker.model.{get_block_adapter()}')


@dataclass
class BlockInfo:
    name: str
    module: torch.nn.Module
    block_adapter: Optional[Type[BlockAdapter]] = None


def get_model_block_infos(adapter: ModelLinkAdapter) -> List[BlockInfo]:
    """获取需要的profile的block列表 block粒度观测时即头处理 TransformerBlock 两个尾处理"""
    block_infos = []  # type: List[BlockInfo]
    args = adapter.get_args()
    model = adapter.get_model()
    if args.use_mcore_models:
        # mcore GPTModel
        block_infos.append(BlockInfo("mcore-embedding", model, block_adapter.McoreEmbeddingAdapter))
        block_infos.append(
            BlockInfo("mcore-transformer-block", model.decoder, block_adapter.McoreTransformerBlockAdapter))
        block_infos.append(BlockInfo("mcore-final-norm", model.decoder, block_adapter.McoreFinalNormAdapter))
        block_infos.append(BlockInfo("mcore-post-process", model, block_adapter.McoreLossAdapter))

    else:
        # legacy GPTModel
        encoder = model.language_model.encoder

        # model.language_model.pre_process
        block_infos.append(BlockInfo("embedding", model.language_model, block_adapter.EmbeddingAdapter))

        block_infos.append(BlockInfo("transformer-block", encoder, block_adapter.TransformerBlockAdapter))

        # encoder.post_norm and encoder.post_process
        block_infos.append(BlockInfo("final-norm", encoder, block_adapter.FinalNormAdapter))

        # model.post_process
        block_infos.append(BlockInfo("post-process", model, block_adapter.LossAdapter))

    return block_infos
