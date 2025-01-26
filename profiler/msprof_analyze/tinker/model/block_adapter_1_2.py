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

from contextlib import nullcontext
from dataclasses import dataclass

import torch
from torch import Tensor

from megatron.core import parallel_state, tensor_parallel, InferenceParams
from megatron.core.packed_seq_params import PackedSeqParams
from megatron.core.utils import make_viewless_tensor
from megatron.training import get_args
from tinker.model import block_adapter_1_1
from tinker.model.block_adapter import BlockAdapter

EmbeddingAdapter = block_adapter_1_1.EmbeddingAdapter
TransformerBlockAdapter = block_adapter_1_1.TransformerBlockAdapter
FinalNormAdapter = block_adapter_1_1.FinalNormAdapter
LossAdapter = block_adapter_1_1.LossAdapter


class DummyDecoder:
    def __init__(self):
        self.input_tensor = None


class McoreEmbeddingAdapter(BlockAdapter):
    """modellink.core.gpt_model_forward"""

    @staticmethod
    def origin_forward(obj, **kwargs):
        model_input_ids = kwargs.get("input_ids", None)
        model_position_ids = kwargs.get("position_ids", None)
        model_attention_mask = kwargs.get("attention_mask", None)
        model_decoder_input = kwargs.get("decoder_input", None)
        model_labels = kwargs.get("labels", None)
        model_inference_params = kwargs.get("inference_params", None)
        model_packed_seq_params = kwargs.get("packed_seq_params", None)
        model_extra_block_kwargs = kwargs.get("extra_block_kwargs", 0)
        model_tokentype_ids = kwargs.get("tokentype_ids", None)
        """modellink.core.gpt_model_forward"""

        args = get_args()
        # Decoder embedding.
        if model_decoder_input is not None:
            pass
        elif obj.pre_process:
            model_decoder_input = obj.embedding(input_ids=model_input_ids, position_ids=model_position_ids)
            if args.scale_emb is not None:
                model_decoder_input = model_decoder_input * args.scale_emb
        else:
            model_decoder_input = None

        # Rotary positional embeddings (embedding is None for PP intermediate devices)
        model_rotary_pos_emb = None
        if obj.position_embedding_type == 'rope':
            rotary_seq_len = obj.model_rotary_pos_emb.get_rotary_seq_len(
                model_inference_params, obj.decoder, model_decoder_input, obj.config)
            model_rotary_pos_emb = obj.model_rotary_pos_emb(rotary_seq_len)

        return model_decoder_input, model_rotary_pos_emb

    def get_output_name(self):
        return ['decoder_input', 'rotary_pos_emb']

    def copy_method_module(self, other):
        # 此decoder用于避免前向报错，但其本身值并不被使用
        other.decoder = DummyDecoder()
        other.embedding = self.module.embedding
        other.model_rotary_pos_emb = self.module.rotary_pos_emb

    def weight_module(self):
        return self.module.embedding, self.module.rotary_pos_emb


class McoreTransformerBlockAdapter(BlockAdapter):
    """megatron.core.transformer.transformer_block.TransformerBlock"""

    @staticmethod
    def origin_forward(obj, **kwargs):
        """modellink.core.transformer_block_forward"""
        model_hidden_states = kwargs.get("hidden_states", None)
        model_attention_mask = kwargs.get("attention_mask", None)
        model_context = kwargs.get("context", None)
        model_context_mask = kwargs.get("context_mask", None)
        model_rotary_pos_emb = kwargs.get("rotary_pos_emb", None)
        model_inference_params = kwargs.get("inference_params", None)
        model_packed_seq_params = kwargs.get("packed_seq_params", None)

        model_hidden_states = obj.preprocess_model_hidden_states(obj, model_hidden_states)
        model_hidden_states = make_viewless_tensor(inp=model_hidden_states, requires_grad=True, keep_graph=True)
        forward_rng_context = obj.get_forward_rng_context(obj)
        forward_fp8_context = obj.get_forward_fp8_context(obj)

        with forward_rng_context and forward_fp8_context:
            # Forward pass.
            if obj.config.recompute_granularity == 'full' and obj.training:
                model_hidden_states = obj._checkpointed_forward(
                    hidden_states=model_hidden_states,
                    attention_mask=model_attention_mask,
                    context=model_context,
                    context_mask=model_context_mask,
                    rotary_pos_emb=model_rotary_pos_emb,
                    packed_seq_params=model_packed_seq_params,
                )
            else:
                for layer in obj.layers:
                    with obj.offload_context:
                        model_hidden_states, model_context = layer(
                            hidden_states=model_hidden_states,
                            attention_mask=model_attention_mask,
                            context=model_context,
                            context_mask=model_context_mask,
                            rotary_pos_emb=model_rotary_pos_emb,
                            inference_params=model_inference_params,
                            packed_seq_params=model_packed_seq_params,
                        )

                    if (
                            torch.is_grad_enabled()
                            and obj.config.cpu_offloading
                            and obj.group_prefetch_offload_commit_async is not None
                    ):
                        model_hidden_states = obj.group_prefetch_offload_commit_async(model_hidden_states)

        return model_hidden_states

    @staticmethod
    def preprocess_model_hidden_states(obj, model_hidden_states):
        if not obj.pre_process:
            model_hidden_states = obj.input_tensor

        if obj.input_embeds_norm and obj.pre_process:
            normalizer = torch.tensor(obj.hidden_size ** 0.5, dtype=model_hidden_states.dtype)
            model_hidden_states = model_hidden_states * normalizer
        return model_hidden_states

    @staticmethod
    def get_forward_rng_context(obj):
        if obj.config.sequence_parallel:
            return tensor_parallel.get_cuda_rng_tracker().fork()
        else:
            return nullcontext()

    @staticmethod
    def get_forward_fp8_context(obj):
        if obj.config.fp8:
            import transformer_engine

            model_fp8_format = {
                "e4m3": transformer_engine.common.recipe.Format.E4M3,
                "hybrid": transformer_engine.common.recipe.Format.HYBRID,
            }[obj.config.fp8]

            forward_fp8_recipe = transformer_engine.common.recipe.DelayedScaling(
                margin=obj.config.fp8_margin,
                interval=obj.config.fp8_interval,
                fp8_format=model_fp8_format,
                amax_compute_algo=obj.config.fp8_amax_compute_algo,
                amax_history_len=obj.config.fp8_amax_history_len,
                override_linear_precision=(False, False, not obj.config.fp8_wgrad),
            )
            forward_fp8_group = None
            if parallel_state.model_parallel_is_initialized():
                forward_fp8_group = parallel_state.get_amax_reduction_group(with_context_parallel=True)

            return transformer_engine.pytorch.fp8_autocast(
                enabled=True, forward_fp8_recipe=forward_fp8_recipe, forward_fp8_group=forward_fp8_group
            )
        else:
            return nullcontext()

    def get_output_name(self):
        return ['hidden_states']

    def copy_method_module(self, other):
        other.layers = self.module.layers

    def weight_module(self):
        return self.module.layers


class McoreFinalNormAdapter(BlockAdapter):

    @staticmethod
    def origin_forward(self, **kwargs):
        """modellink.core.transformer_block_forward"""
        model_hidden_states = kwargs.get("hidden_states", None)
        model_hidden_states = self.final_layernorm(model_hidden_states)

        return model_hidden_states

    def get_output_name(self):
        return ['hidden_states']

    def copy_method_module(self, other):
        other.final_layernorm = self.module.final_layernorm

    def weight_module(self):
        return self.module.final_layernorm


class McoreLossAdapter(BlockAdapter):
    """modellink.core.gpt_model_forward"""

    @staticmethod
    def origin_forward(obj, **kwargs):
        """modellink.core.gpt_model_forward"""
        model_input_ids = kwargs.get("input_ids", None)
        model_label = kwargs.get("label", None)
        model_hidden_states = kwargs.get("hidden_states", None)
        model_position_ids = kwargs.get("position_ids", None)
        model_attention_mask = kwargs.get("attention_mask", None)
        model_decoder_input = kwargs.get("decoder_input", None)
        model_labels = kwargs.get("labels", None)
        model_inference_params = kwargs.get("inference_params", None)
        model_packed_seq_params = kwargs.get("packed_seq_params", None)
        model_extra_block_kwargs = kwargs.get("extra_block_kwargs", None)
        model_tokentype_ids = kwargs.get("tokentype_ids", None)

        args = get_args()
        # logits and loss
        output_weight = None
        if obj.share_embeddings_and_output_weights:
            output_weight = obj.shared_embedding_or_output_weight()

        if args.dim_model_base is not None:
            model_hidden_states = model_hidden_states / (args.hidden_size / args.dim_model_base)
        logits, _ = obj.output_layer(model_hidden_states, weight=output_weight)
        # new add to scale logits
        if args.output_multiplier_scale:
            logits = logits * args.output_multiplier_scale

        if args.output_logit_softcapping:
            logits = logits / args.output_logit_softcapping
            logits = torch.tanh(logits)
            logits = logits * args.output_logit_softcapping

        if model_labels is None:
            # [s b h] => [b s h]
            return logits.transpose(0, 1).contiguous()

        if args.is_instruction_dataset:
            model_labels = model_labels[:, 1:].contiguous()
            logits = logits[:-1, :, :].contiguous()

        loss = obj.compute_language_model_loss(model_labels, logits)

        return loss

    def get_output_name(self):
        return ['loss']

    def copy_method_module(self, other):
        other.output_layer = self.module.output_layer
        other.compute_language_model_loss = self.module.compute_language_model_loss
        other.shared_embedding_or_output_weight = self.module.shared_embedding_or_output_weight

    def weight_module(self):
        return self.module.output_layer
