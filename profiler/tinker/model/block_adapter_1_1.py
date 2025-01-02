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

from megatron import core
from megatron.core import tensor_parallel
from megatron.legacy.model.gpt_model import post_language_model_processing
from tinker.megatron_patch.microbatches import get_num_microbatches
from tinker.model.block_adapter import BlockAdapter


@dataclass
class TransformerForwardInput:
    hidden_states: any = None
    attention_mask: any = None
    encoder_output: any = None
    enc_dec_attn_mask: any = None
    retriever_input: any = None
    retriever_output: any = None
    retriever_attn_mask: any = None
    inference_params: any = None
    rotary_pos_emb: any = None


class TransformerBlockAdapter(BlockAdapter):
    """parallel_transformer_forward"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, input_data: TransformerForwardInput):
        hidden_states = input_data.hidden_states
        attention_mask = input_data.attention_mask
        encoder_output = input_data.encoder_output
        enc_dec_attn_mask = input_data.enc_dec_attn_mask
        retriever_input = input_data.retriever_input
        retriever_output = input_data.retriever_output
        retriever_attn_mask = input_data.retriever_attn_mask
        inference_params = input_data.inference_params
        rotary_pos_emb = input_data.rotary_pos_emb

        #Checks.
        if inference_params:
            if self.recompute_granularity is not None:
                raise ValueError('inference does not work with activation checkpointing')
            
        if not self.pre_process:
            # See set_input_tensor()
            hidden_states = self.input_tensor

        # Viewless tensor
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
            hidden_states = hidden_states * (self.hidden_size ** 0.5)

        hidden_states = core.utils.make_viewless_tensor(
            hidden_states,
            requires_grad=True,
            keep_graph=True,
        )

        # RNG context.
        if self.sequence_parallel:
            rng_context = tensor_parallel.get_cuda_rng_tracker().fork()
        else:
            rng_context = nullcontext()

        # Forward layers
        with rng_context:
            # The fp8_autocast context manager is a no-op when enabled=True
            # The if...else serves to short circuit name resolution for fp8_autocast
            with transformer_engine.pytorch.fp8_autocast(
                    enabled=self.use_fp8,
                    fp8_recipe=self.fp8_recipe,
                    fp8_group=self.fp8_group
            )   if self.use_fp8 else nullcontext():
                # Determine if the current iteration is first microbatch
                if self.num_microbatches_in_previous_step != get_num_microbatches():
                    self.microbatch_count = 0 # Reset count on new batch size rampup interval
                self.num_microbatches_in_previous_step = get_num_microbatches()
                is_first_microbatch = self.microbatch_count % get_num_microbatches() == 0

                # Forward pass.
                if self.recompute_granularity == 'full':
                    hidden_states = self._checkpointed_forward(hidden_states,
                                                               attention_mask,
                                                               encoder_output,
                                                               enc_dec_attn_mask,
                                                               rotary_pos_emb,
                                                               is_first_microbatch)
                else:
                    forward_kwargs = {
                        'encoder_output': encoder_output,
                        'enc_dec_attn_mask': enc_dec_attn_mask,
                        'inference_params': inference_params,
                    }

                if self.transformer_impl == 'transformer_engine':
                    forward_kwargs['is_first_microbatch'] = is_first_microbatch
                    forward_kwargs['checkpoint_core_attention'] = self.checkpoint_core_attention
                    if self.transformer_engine_v_0_10:
                        forward_kwargs['rotary_pos_emb'] = rotary_pos_emb
                    else:
                        forward_kwargs['rotary_pos_emb'] = rotary_pos_emb
                        forward_kwargs['retriever_input'] = retriever_input
                        forward_kwargs['retriever_output'] = retriever_output
                        forward_kwargs['retriever_attn_mask'] = retriever_attn_mask
                    
                    for index in range(self.num_layers):
                        layer = self._get_layer(index)

                        hidden_states = layer(
                            hidden_states,
                            attention_mask,
                            **forward_kwargs)
                        
                        # First Retro decoder layer returns both hidden_states
                        # and retriever_output. Make retriever_output available
                        # to subsequence Retro layers.
                        if isinstance(hidden_states, tuple):
                            if len(hidden_states) != 2:
                                raise ValueError("hidden_states should be a tuple of length 2")
                            hidden_states, retriever_output = hidden_states
                            forward_kwargs["retriever_output"] = retriever_output

                    # Skip counter update for eval and activation checkpointing
                    if torch.is_grad_enabled() and self.training:
                        self.microbatch_count += 1
            return hidden_states
        
    def get_output_name(self):
        return ['hidden_states']
    
    def copy_method_module(self, other):
        other._get_layer = self.module._get_layer
        other.layers = self.module.layers
        other._checkpointed_forward = self.module._checkpointed_forward  # 其实没必要，因为profile时不会用到，但可起到标注作用
        if other.transformer_impl == 'transformer_engine':
            global transformer_engine
            # noinsepction PyUnresolvedReferences
            import transformer_engine
    
    def weight_module(self):
        return self.module


@dataclass
class EmbeddingForwardInput:
    enc_input_ids: any = None
    enc_position_ids: any = None
    enc_attn_mask: any = None
    dec_input_ids: any = None
    dec_position_ids: any = None
    dec_attn_mask: any = None
    retriever_input_ids: any = None
    retriever_position_ids: any = None
    retriever_attn_mask: any = None
    enc_dec_attn_mask: any = None
    tokentype_ids: any = None
    inference_params: any = None
    pooling_sequence_index: any = 0
    enc_hidden_states: any = None
    output_enc_hidden: any = False


class EmbeddingAdapter(BlockAdapter):
    """megatron.legacy.model.language_model.TransformerLanguageModel.forward"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, input_data: EmbeddingForwardInput):
        enc_input_ids = input_data.enc_input_ids
        enc_position_ids = input_data.enc_position_ids
        enc_attn_mask = input_data.enc_attn_mask
        dec_input_ids = input_data.dec_input_ids
        dec_position_ids = input_data.dec_position_ids
        dec_attn_mask = input_data.dec_attn_mask
        retriever_input_ids = input_data.retriever_input_ids
        retriever_position_ids = input_data.retriever_position_ids
        retriever_attn_mask = input_data.retriever_attn_mask
        enc_dec_attn_mask = input_data.enc_dec_attn_mask
        tokentype_ids = input_data.tokentype_ids
        inference_params = input_data.inference_params
        pooling_sequence_index = input_data.pooling_sequence_index
        enc_hidden_states = input_data.enc_hidden_states
        output_enc_hidden = input_data.output_enc_hidden
        
        # Encoder embedding.
        if self.pre_process:
            encoder_input = self.embedding(enc_input_ids, enc_position_ids,
                                           tokentype_ids=tokentype_ids)
        else:
            encoder_input = None
        
        # Retriever embedding.
        if self.add_retriever and self.pre_process:
            retriever_input = self.embedding(retriever_input_ids,
                                             retriever_position_ids,
                                             tokentype_ids=tokentype_ids)
        else:
            retriever_input = None

        # Rotary positional embeddings
        rotary_pos_emb = None
        if self.use_rotary_position_embeddings:
            if inference_params is not None:
                rotary_pos_emb = \
                    self.rotary_pos_emb(inference_params.max_sequence_length)
            else:
                rotary_pos_emb = self.rotary_pos_emb(self.seq_length)

        return encoder_input, rotary_pos_emb
    
    def get_output_name(self):
        return ['encoder_input', 'rotary_pos_emb']
    
    def copy_method_module(self, other):
        other.embedding = self.module.embedding
        if other.use_rotary_position_embeddings:
            other.rotary_pos_emb = self.module.rotary_pos_emb

    def weight_module(self):
        return self.module.embedding
    

class FinalNormAdapter(BlockAdapter):
    """ParallelTransformer forward 中 self.final_norm 相关部分"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, hidden_states):
        hidden_states = self.final_norm(hidden_states)

        return hidden_states
    
    def get_output_name(self):
        return ['hidden_states']

    def copy_method_module(self, other):
        other.final_norm = self.module.final_norm

    def weight_module(self):
        return self.module.final_norm
    

@dataclass
class LossForwardInput:
    input_ids: any = None
    position_ids: any = None
    attention_mask: any = None
    lm_output: any = None
    retriever_input_ids: any = None
    retriever_position_ids: any = None
    retriever_attn_mask: any = None
    labels: any = None
    tokentype_ids: any = None
    inference_params: any = None


class LossAdapter(BlockAdapter):
    """modellink.model.GPTModel"""

    def __init__(self):
        pass

    @staticmethod
    def origin_forward(self, input_data: LossForwardInput):
        input_ids = input_data.input_ids
        position_ids = input_data.position_ids
        attention_mask = input_data.attention_mask
        lm_output = input_data.lm_output
        retriever_input_ids = input_data.retriever_input_ids
        retriever_position_ids = input_data.retriever_position_ids
        retriever_attn_mask = input_data.retriever_attn_mask
        labels = input_data.labels
        tokentype_ids = input_data.tokentype_ids 
        inference_params = input_data.inference_params

        output = post_language_model_processing(
            lm_output, labels,
            # 此处不进行判断 而直接输入该形状匹配的内容
            self.logit_weights,
            self.parallel_output,
            self.fp16_lm_cross_entropy)
        
        return output
    
    def get_output_name(self):
        return ["output"]
    
    def copy_method_module(self, other):
        # git 适配 not self.untie_embeddings_and_output_weights 情况
        if other.untie_embeddings_and_output_weights:
            other.logit_weights = self.module.language_model.output_layer.weight
        else:
            other.logit_weights = self.module.language_model.embedding.word_embeddings.weight
        
    def weight_module(self):
        return self.module.language_model.output_layer
