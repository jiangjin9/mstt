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
from megatron.core.model_packed_seq_params import PackedSeqParams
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
    model_input_ids: Tensor = None
    model_position_ids: Tensor = None
    model_attention_mask: Tensor = None
    model_decoder_input: Tensor = None
    model_labels: Tensor = None
    model_inference_params: InferenceParams = None
    model_packed_seq_params: PackedSeqParams = None
    model_extra_block_kwargs: dict = None
    model_tokentype_ids=None


class McoreEmbeddingAdapter(BlockAdapter):
    """modellink.core.gpt_model_forward"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, input_data: McoreForwardInput):
        model_input_ids = input_data.model_input_ids
        model_position_ids = input_data.model_position_ids
        model_attention_mask = input_data.model_attention_mask
        model_decoder_input = input_data.model_decoder_input
        model_labels = input_data.model_labels
        model_inference_params = input_data.model_inference_params
        model_packed_seq_params = input_data.model_packed_seq_params
        model_extra_block_kwargs = input_data.model_extra_block_kwargs
        model_tokentype_ids = input_data.model_tokentype_ids
        """modellink.core.gpt_model_forward"""
  
        args = get_args()
        # Decoder embedding.
        if model_decoder_input is not None:
            pass
        elif self.pre_process:
            model_decoder_input = self.embedding(model_input_ids=model_input_ids, model_position_ids=model_position_ids)
            if args.scale_emb is not None:
                model_decoder_input = model_decoder_input * args.scale_emb
        else:
            model_decoder_input = None

        # Rotary positional embeddings (embedding is None for PP intermediate devices)
        model_rotary_pos_emb = None
        if self.position_embedding_type == 'rope':
            rotary_seq_len = self.model_rotary_pos_emb.get_rotary_seq_len(
                model_inference_params, self.decoder, model_decoder_input, self.config)
            model_rotary_pos_emb = self.model_rotary_pos_emb(rotary_seq_len)

        return model_decoder_input, model_rotary_pos_emb
    
    def get_output_name(self):
        return ['model_decoder_input', 'model_rotary_pos_emb']
    
    def copy_method_module(self, other):
        # 此decoder用于避免前向报错，但其本身值并不被使用
        other.decoder = DummyDecoder()
        other.embedding = self.module.embedding
        other.model_rotary_pos_emb = self.module.model_rotary_pos_emb

    def weight_module(self):
        return self.module.embedding, self.module.model_rotary_pos_emb


@dataclass
class McoreTransformerForwardInput:
    model_hidden_states: Tensor = None
    model_attention_mask: Tensor = None
    model_context: Tensor = None
    model_context_mask: Tensor = None
    model_rotary_pos_emb: Tensor = None
    model_inference_params: InferenceParams = None
    model_packed_seq_params: PackedSeqParams = None


class McoreTransformerBlockAdapter(BlockAdapter):
    """megatron.core.transformer.transformer_block.TransformerBlock"""

    def __init__(self):
        pass
    
    @staticmethod
    def origin_forward(self, input_data: McoreTransformerForwardInput):
        """modellink.core.transformer_block_forward"""
        model_hidden_states = input_data.model_hidden_states
        model_attention_mask = input_data.model_attention_mask
        model_context = input_data.model_context
        model_context_mask = input_data.model_context_mask
        model_rotary_pos_emb = input_data.model_rotary_pos_emb
        model_inference_params = input_data.model_inference_params
        model_packed_seq_params = input_data.model_packed_seq_params

        model_hidden_states = self.preprocess_model_hidden_states(model_hidden_states)
        model_hidden_states = self.make_viewless_tensor(model_hidden_states)
        forward_rng_context = self.get_forward_rng_context()
        forward_fp8_context = self.get_forward_fp8_context()

        with forward_rng_context and forward_fp8_context:
            # Forward pass.
            if self.config.recompute_granularity == 'full' and self.training:
                model_hidden_states = self._checkpointed_forward(
                    model_hidden_states=model_hidden_states,
                    model_attention_mask=model_attention_mask,
                    model_context=model_context,
                    model_context_mask=model_context_mask,
                    model_rotary_pos_emb=model_rotary_pos_emb,
                    model_packed_seq_params=model_packed_seq_params,
                )
            else:
                for layer in self.layers:
                    with self.offload_context:
                        model_hidden_states, model_context = layer(
                            model_hidden_states=model_hidden_states,
                            model_attention_mask=model_attention_mask,
                            model_context=model_context,
                            model_context_mask=model_context_mask,
                            model_rotary_pos_emb=model_rotary_pos_emb,
                            model_inference_params=model_inference_params,
                            model_packed_seq_params=model_packed_seq_params,
                        )

                    if (
                            torch.is_grad_enabled()
                            and self.config.cpu_offloading
                            and self.group_prefetch_offload_commit_async is not None
                    ):
                        model_hidden_states = self.group_prefetch_offload_commit_async(model_hidden_states)

        return model_hidden_states
    
    def preprocess_hidden_states(self, model_hidden_states, model_attention_mask):
        if not self.pre_process:
            model_hidden_states = self.input_tensor

        if self.input_embeds_norm and self.pre_process:
            normalizer = torch.tensor(self.hidden_size ** 0.5, dtype=model_hidden_states.dtype)
            model_hidden_states = model_hidden_states * normalizer
        return model_hidden_states

    def make_viewless_tensor(self, inp):
        return make_viewless_tensor(inp=inp, requires_grad=True, keep_graph=True)
    
    def get_rng_context(self):
        if self.config.sequence_parallel:
            return tensor_parallel.get_cuda_rng_tracker().fork()
        else:
            return nullcontext()

    def get_fp8_context(self):
        if self.config.fp8:
            import transformer_engine

            model_fp8_format = {
                "e4m3": transformer_engine.common.recipe.Format.E4M3,
                "hybrid": transformer_engine.common.recipe.Format.HYBRID,
            }[self.config.fp8]

            forward_fp8_recipe = transformer_engine.common.recipe.DelayedScaling(
                margin=self.config.fp8_margin,
                interval=self.config.fp8_interval,
                model_fp8_format=model_fp8_format,
                amax_compute_algo=self.config.fp8_amax_compute_algo,
                amax_history_len=self.config.fp8_amax_history_len,
                override_linear_precision=(False, False, not self.config.fp8_wgrad),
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
        return ['model_hidden_states']
    
    def copy_method_module(self, other):
        other.layers = self.module.layers

    def weight_module(self):
        return self.module.layers
    

class McoreFinalNormAdapter(BlockAdapter):

    def __init__(self):
        pass
    
    @staticmethod
    def origin_forward(self, model_hidden_states: Tensor = None):
        """modellink.core.transformer_block_forward"""
        model_hidden_states = self.final_layernorm(model_hidden_states)

        return model_hidden_states
    
    def get_output_name(self):
        return ['model_hidden_states']
    
    def copy_method_module(self, other):
        other.final_layernorm = self.module.final_layernorm

    def weight_module(self):
        return self.module.final_layernorm
    

@dataclass
class McoreLossForwardInput:
    model_input_ids: Tensor = None
    model_label: any = None
    model_hidden_states: any = None
    model_position_ids: Tensor = None
    model_attention_mask: Tensor = None
    model_decoder_input: Tensor = None
    model_labels: Tensor = None
    model_inference_params: InferenceParams = None
    model_packed_seq_params: PackedSeqParams = None
    model_extra_block_kwargs: dict = None
    model_tokentype_ids: any = None


class McoreLossAdapter(BlockAdapter):
    """modellink.core.gpt_model_forward"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, input_data: McoreLossForwardInput):
        """modellink.core.gpt_model_forward"""
        model_input_ids = input_data.model_input_ids
        model_label = input_data.model_label
        model_hidden_states = input_data.model_hidden_states
        model_position_ids = input_data.model_position_ids
        model_attention_mask = input_data.model_attention_mask
        model_decoder_input = input_data.model_decoder_input
        model_labels = input_data.model_labels
        model_inference_params = input_data.model_inference_params
        model_packed_seq_params = input_data.model_packed_seq_params
        model_extra_block_kwargs = input_data.model_extra_block_kwargs
        model_tokentype_ids = input_data.model_tokentype_ids

        args = get_args()
        # logits and loss
        output_weight = None
        if self.share_embeddings_and_output_weights:
            output_weight = self.shared_embedding_or_output_weight()

        if args.dim_model_base is not None:
            model_hidden_states = model_hidden_states / (args.hidden_size / args.dim_model_base)
        logits, _ = self.output_layer(model_hidden_states, weight=output_weight)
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

        loss = self.compute_language_model_loss(model_labels, logits)

        return loss

    def get_output_name(self):
        return ['loss']
    
    def copy_method_module(self, other):
        other.output_layer = self.module.output_layer
        other.compute_language_model_loss = self.module.compute_language_model_loss
        other.shared_embedding_or_output_weight = self.module.shared_embedding_or_output_weight

    def weight_module(self):
        return self.module.output_layer
