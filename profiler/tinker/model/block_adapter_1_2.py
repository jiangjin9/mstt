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
from meagtron.core.utils import make_viewless_tensor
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


@dataclass
class McoreForwardInput:
    input_ids: Tensor = None
    position_ids: Tensor = None
    attention_mask: Tensor = None
    decoder_input: Tensor = None
    labels: Tensor = None
    inference_params: InferenceParams = None
    packed_seq_params: PackedSeqParams = None
    extra_block_kwargs: dict = None
    tokentype_ids=None


class McoreEmbeddingAdapter(BlockAdapter):
    """modellink.core.gpt_model_forward"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, input_data: McoreForwardInput):
        input_ids = input_data.input_ids
        position_ids = input_data.position_ids
        attention_mask = input_data.attention_mask
        decoder_input = input_data.decoder_input
        labels = input_data.labels
        inference_params = input_data.inference_params
        packed_seq_params = input_data.packed_seq_params
        extra_block_kwargs = input_data.extra_block_kwargs
        tokentype_ids = input_data.tokentype_ids
        """modellink.core.gpt_model_forward"""
        # If decoder_input is provides (not None), then input_ids and position_ids are ignored.
        # Otherwise, apply embedding layer on input_ids and position_ids to get decoder_input.
        args = get_args()
        # Decoder embedding.
        if decoder_input is not None:
            pass
        elif self.pre_process:
            decoder_input = self.embedding(input_ids=input_ids, position_ids=position_ids)
            if args.scale_emb is not None:
                decoder_input = decoder_input * args.scale_emb
        else:
            # intermediate stage of pipeline
            # decoder will get hidden_states from encoder.input_tensor
            decoder_input = None

        # Rotary positional embeddings (embedding is None for PP intermediate devices)
        rotary_pos_emb = None
        if self.position_embedding_type == 'rope':
            rotary_seq_len = self.rotary_pos_emb.get_rotary_seq_len(
                inference_params, self.decoder, decoder_input, self.config
            )
            rotary_pos_emb = self.rotary_pos_emb(rotary_seq_len)

        return decoder_input, rotary_pos_emb
    
    def get_output_name(self):
        return ['decoder_input', 'rotary_pos_emb']
    
    def copy_method_module(self, other):
        # 此decoder用于避免前向报错，但其本身值并不被使用
        other.decoder = DummyDecoder()
        other.embedding = self.module.embedding
        other.rotary_pos_emb = self.module.rotary_pos_emb

    def weight_module(self):
        return self.module.embedding, self.module.rotary_pos_emb


@dataclass
class McoreTransformerForwardInput:
    hidden_states: Tensor = None
    attention_mask: Tensor = None
    context: Tensor = None
    context_mask: Tensor = None
    rotary_pos_emb: Tensor = None
    inference_params: InferenceParams = None
    packed_seq_params: PackedSeqParams = None


class McoreTransformerBlockAdapter(BlockAdapter):
    """megatron.core.transformer.transformer_block.TransformerBlock"""

    def __init__(self):
        pass
    
    @staticmethod
    def origin_forward(self, input_data: McoreTransformerForwardInput):
        """modellink.core.transformer_block_forward"""
        hidden_states = input_data.hidden_states
        attention_mask = input_data.attention_mask
        context = input_data.context
        context_mask = input_data.context_mask
        rotary_pos_emb = input_data.rotary_pos_emb
        inference_params = input_data.inference_params
        packed_seq_params = input_data.packed_seq_params

        # hidden_states (float): [s, b, h]
        # attention_mask (bool): [1, 1, s, s]

        if not self.pre_process:
            # See set_input_tensor()
            hidden_states = self.input_tensor

        # Viewless tensor.
        # - We only need to create a viewless tensor in the case of micro batch
        #   size (mbs) == 1, since in this case, 'hidden_states.transpose()'
        #   above creates a view tensor, and '.contiguous()' is a pass-through.
        #   For mbs >= 2, '.contiguous()' creates a new tensor, eliminating
        #   the need to make it viewless.
        #
        #   However, we don't explicitly check mbs == 1 here because
        #   make_viewless_tensor() has negligible overhead when its input
        #   is already viewless.
        #
        # - For the 'else' case above, calling make_viewless_tensor() here is
        #   likely redundant, since p2p_communication.py (likely originator)
        #   already creates viewless tensors. That said, make_viewless_tensor()
        #   is called here to be future-proof and corner-case-proof.
        if self.input_embeds_norm and self.pre_process:
            normalizer = torch.tensor(self.hidden_size ** 0.5, dtype=hidden_states.dtype)
            hidden_states = hidden_states * normalizer

        hidden_states = make_viewless_tensor(
            inp=hidden_states, requires_grad=True, keep_graph=True,
        )

        if self.config.sequence_parallel:
            rng_context = tensor_parallel.get_cuda_rng_tracker().fork()
        else:
            rng_context = nullcontext()

        if self.config.fp8:
            import transformer_engine  # To keep out TE dependency when not training in fp8

            if self.config.fp8 == "e4m3":
                fp8_format = transformer_engine.common.recipe.Format.E4M3
            elif self.config.fp8 == "hybrid":
                fp8_format = transformer_engine.common.recipe.Format.HYBRID
            else:
                raise ValueError("E4M3 and HYBRID are the only supported FP8 formats.")

            fp8_recipe = transformer_engine.common.recipe.DelayedScaling(
                margin=self.config.fp8_margin,
                interval=self.config.fp8_interval,
                fp8_format=fp8_format,
                amax_compute_algo=self.config.fp8_amax_compute_algo,
                amax_history_len=self.config.fp8_amax_history_len,
                override_linear_precision=(False, False, not self.config.fp8_wgrad),
            )
            fp8_group = None
            if parallel_state.model_parallel_is_initialized():
                fp8_group = parallel_state.get_amax_reduction_group(with_context_parallel=True)
            fp8_context = transformer_engine.pytorch.fp8_autocast(
                enabled=True, fp8_recipe=fp8_recipe, fp8_group=fp8_group
            )
        else:
            fp8_context = nullcontext()

        with rng_context and fp8_context:
            # Forward pass.
            if self.config.recompute_granularity == 'full' and self.training:
                hidden_states = self._checkpointed_forward(
                    hidden_states=hidden_states,
                    attention_mask=attention_mask,
                    context=context,
                    context_mask=context_mask,
                    rotary_pos_emb=rotary_pos_emb,
                    packed_seq_params=packed_seq_params,
                )
            else:
                for layer in self.layers:
                    with self.offload_context:
                        hidden_states, context = layer(
                            hidden_states=hidden_states,
                            attention_mask=attention_mask,
                            context=context,
                            context_mask=context_mask,
                            rotary_pos_emb=rotary_pos_emb,
                            inference_params=inference_params,
                            packed_seq_params=packed_seq_params,
                        )

                    if (
                            torch.is_grad_enabled()
                            and self.config.cpu_offloading
                            and self.group_prefetch_offload_commit_async is not None
                    ):
                        hidden_states = self.group_prefetch_offload_commit_async(hidden_states)

        return hidden_states

    def get_output_name(self):
        return ['hidden_states']
    
    def copy_method_module(self, other):
        other.layers = self.module.layers

    def weight_module(self):
        return self.module.layers
    

class McoreFinalNormAdapter(BlockAdapter):

    def __init__(self):
        pass
    
    @staticmethod
    def origin_forward(self, hidden_states: Tensor = None):
        """modellink.core.transformer_block_forward"""
        hidden_states = self.final_layernorm(hidden_states)

        return hidden_states
    
    def get_output_name(self):
        return ['hidden_states']
    
    def copy_method_module(self, other):
        other.final_layernorm = self.module.final_layernorm

    def weight_module(self):
        return self.module.final_layernorm
    

@dataclass
class McoreLossForwardInput:
    input_ids: Tensor = None
    label: any = None
    hidden_states: any = None
    position_ids: Tensor = None
    attention_mask: Tensor = None
    decoder_input: Tensor = None
    labels: Tensor = None
    inference_params: InferenceParams = None
    packed_seq_params: PackedSeqParams = None
    extra_block_kwargs: dict = None
    tokentype_ids: any = None


class McoreLossAdapter(BlockAdapter):
    """modellink.core.gpt_model_forward"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, input_data: McoreLossForwardInput):
        """modellink.core.gpt_model_forward"""
        input_ids = input_data.input_ids
        label = input_data.label
        hidden_states = input_data.hidden_states
        position_ids = input_data.position_ids
        attention_mask = input_data.attention_mask
        decoder_input = input_data.decoder_input
        labels = input_data.labels
        inference_params = input_data.inference_params
        packed_seq_params = input_data.packed_seq_params
        extra_block_kwargs = input_data.extra_block_kwargs
        tokentype_ids = input_data.tokentype_ids

        args = get_args()
        # logits and loss
        output_weight = None
        if self.share_embeddings_and_output_weights:
            output_weight = self.shared_embedding_or_output_weight()

        if args.dim_model_base is not None:
            hidden_states = hidden_states / (args.hidden_size / args.dim_model_base)
        logits, _ = self.output_layer(hidden_states, weight=output_weight)
        # new add to scale logits
        if args.output_multiplier_scale:
            logits = logits * args.output_multiplier_scale

        if args.output_logit_softcapping:
            logits = logits / args.output_logit_softcapping
            logits = torch.tanh(logits)
            logits = logits * args.output_logit_softcapping

        if labels is None:
            # [s b h] => [b s h]
            return logits.transpose(0, 1).contiguous()

        if args.is_instruction_dataset:
            labels = labels[:, 1:].contiguous()
            logits = logits[:-1, :, :].contiguous()

        loss = self.compute_language_model_loss(labels, logits)

        return loss

    def get_output_name(self):
        return ['loss']
    
    def copy_method_module(self, other):
        other.output_layer = self.module.output_layer
        other.compute_language_model_loss = self.module.compute_language_model_loss
        other.shared_embedding_or_output_weight = self.module.shared_embedding_or_output_weight

    def weight_module(self):
        return self.module.output_layer
