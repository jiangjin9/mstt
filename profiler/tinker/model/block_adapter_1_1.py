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


class TransformerBlockAdapter(BlockAdapter):
    """parallel_transformer_forward"""

    @staticmethod
    def origin_forward(obj, **kwargs):
        model_hidden_states = kwargs.get("hidden_states", None)
        model_attention_mask = kwargs.get("attention_mask", None)
        model_encoder_output = kwargs.get("encoder_output", None)
        model_enc_model_dec_attn_mask = kwargs.get("enc_model_dec_attn_mask", None)
        model_retriever_input = kwargs.get("retriever_input", None)
        model_retriever_output = kwargs.get("retriever_output", None)
        model_retriever_attn_mask = kwargs.get("retriever_attn_mask", None)
        model_inference_params = kwargs.get("inference_params", None)
        model_rotary_pos_emb = kwargs.get("rotary_pos_emb", None)

        # Checks.
        if model_inference_params:
            if obj.recompute_granularity is not None:
                raise ValueError('inference does not work with activation checkpointing')

        model_hidden_states = obj.preprocess_model_hidden_states(obj, model_hidden_states)
        model_hidden_states = core.utils.make_viewless_tensor(model_hidden_states, requires_grad=True, keep_graph=True)

        forward_rng_context = obj.get_forward_rng_context(obj)
        forward_fp8_context = obj.get_forward_fp8_context(obj)

        with forward_rng_context, forward_fp8_context:
            if obj.num_microbatches_in_previous_step != get_num_microbatches():
                obj.microbatch_count = 0
            obj.num_microbatches_in_previous_step = get_num_microbatches()
            is_first_microbatch = obj.microbatch_count % get_num_microbatches() == 0

            # Forward pass.
            if obj.recompute_granularity == 'full':
                model_hidden_states = obj.checkpointed_forward(
                    model_hidden_states,
                    model_attention_mask,
                    model_encoder_output,
                    model_enc_model_dec_attn_mask,
                    model_rotary_pos_emb,
                    is_first_microbatch)
            else:
                forward_pass_kwargs = obj.prepare_forward_pass_kwargs(
                    obj,
                    model_attention_mask=model_attention_mask,
                    model_encoder_output=model_encoder_output,
                    model_enc_model_dec_attn_mask=model_enc_model_dec_attn_mask,
                    model_inference_params=model_inference_params,
                    model_retriever_input=model_retriever_input,
                    model_retriever_output=model_retriever_output,
                    model_retriever_attn_mask=model_retriever_attn_mask,
                    model_rotary_pos_emb=model_rotary_pos_emb,
                    is_first_microbatch=is_first_microbatch)

                for index in range(obj.num_layers):
                    layer = obj._get_layer(index)
                    model_hidden_states = layer(model_hidden_states, model_attention_mask, **forward_pass_kwargs)

                    if isinstance(model_hidden_states, tuple):
                        if len(model_hidden_states) != 2:
                            raise ValueError("model_hidden_states should be a tuple of length 2")
                        model_hidden_states, model_retriever_output = model_hidden_states
                        forward_pass_kwargs['model_retriever_output'] = model_retriever_output

        obj.update_microbatch_count(obj)
        return model_hidden_states

    @staticmethod
    def preprocess_model_hidden_states(obj, model_hidden_states):
        if not obj.pre_process:
            model_hidden_states = obj.input_tensor
        if obj.input_embeds_norm and obj.pre_process:
            model_hidden_states = model_hidden_states * (obj.hidden_size ** 0.5)
        return model_hidden_states

    @staticmethod
    def get_forward_rng_context(obj):
        if obj.sequence_parallel:
            return tensor_parallel.get_cuda_rng_tracker().fork()
        else:
            return nullcontext()

    @staticmethod
    def get_forward_fp8_context(obj):
        if obj.use_fp8:
            return transformer_engine.pytorch.fp8_autocast(enabled=True,
                                                           fp8_recipe=obj.fp8_recipe,
                                                           fp8_group=obj.fp8_group)
        else:
            return nullcontext()

    @staticmethod
    def prepare_forward_pass_kwargs(obj, **kwargs):
        forward_pass_kwargs = {
            'encoder_output': kwargs['model_encoder_output'],
            'enc_dec_attn_mask': kwargs['model_enc_model_dec_attn_mask'],
            'inference_params': kwargs['model_inference_params'],
        }

        if obj.transformer_impl == 'transformer_engine':
            forward_pass_kwargs['is_first_microbatch'] = kwargs['is_first_microbatch']
            forward_pass_kwargs['checkpoint_core_attention'] = obj.checkpoint_core_attention
            if obj.tansformer_engine_v_0_10:
                forward_pass_kwargs['rotary_pos_emb'] = kwargs['model_rotary_pos_emb']
        else:
            forward_pass_kwargs['rotary_pos_emb'] = kwargs['model_rotary_pos_emb']
            forward_pass_kwargs['retriever_input'] = kwargs['model_retriever_input']
            forward_pass_kwargs['retriever_output'] = kwargs['model_retriever_output']
            forward_pass_kwargs['retriever_attn_mask'] = kwargs['model_retriever_attn_mask']

        return forward_pass_kwargs

    @staticmethod
    def update_microbatch_count(obj):
        if torch.is_grad_enabled() and obj.training:
            obj.microbatch_count += 1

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


class EmbeddingAdapter(BlockAdapter):
    """megatron.legacy.model.language_model.TransformerLanguageModel.forward"""

    @staticmethod
    def origin_forward(obj, **kwargs):
        model_enc_input_ids = kwargs.get("enc_input_ids", None)
        model_enc_model_position_ids = kwargs.get("enc_model_position_ids", None)
        model_enc_attn_mask = kwargs.get("enc_attn_mask", None)
        model_dec_input_ids = kwargs.get("dec_input_ids", None)
        model_dec_model_position_ids = kwargs.get("dec_model_position_ids", None)
        model_dec_attn_mask = kwargs.get("dec_attn_mask", None)
        model_retriever_input_ids = kwargs.get("retriever_input_ids", None)
        model_retriever_model_position_ids = kwargs.get("retriever_model_position_ids", None)
        model_retriever_attn_mask = kwargs.get("retriever_attn_mask", None)
        model_enc_model_dec_attn_mask = kwargs.get("enc_model_dec_attn_mask", None)
        model_tokentype_ids = kwargs.get("tokentype_ids", None)
        model_inference_params = kwargs.get("inference_params", None)
        model_pooling_sequence_index = kwargs.get("pooling_sequence_index", 0)
        model_enc_model_hidden_states = kwargs.get("enc_model_hidden_states", None)
        model_output_enc_hidden = kwargs.get("output_enc_hidden", False)

        # Encoder embedding.
        if obj.pre_process:
            encoder_input = obj.embedding(model_enc_input_ids, model_enc_model_position_ids,
                                          tokentype_ids=model_tokentype_ids)
        else:
            encoder_input = None

        # Retriever embedding.
        if obj.add_retriever and obj.pre_process:
            model_retriever_input = obj.embedding(model_retriever_input_ids,
                                                  model_retriever_model_position_ids,
                                                  tokentype_ids=model_tokentype_ids)
        else:
            model_retriever_input = None

        # Rotary positional embeddings
        model_rotary_pos_emb = None
        if obj.use_rotary_position_embeddings:
            if model_inference_params is not None:
                model_rotary_pos_emb = obj.model_rotary_pos_emb(model_inference_params.max_sequence_length)
            else:
                model_rotary_pos_emb = obj.model_rotary_pos_emb(obj.seq_length)

        return encoder_input, model_rotary_pos_emb

    def get_output_name(self):
        return ['encoder_input', 'rotary_pos_emb']

    def copy_method_module(self, other):
        other.embedding = self.module.embedding
        if other.use_rotary_position_embeddings:
            other.model_rotary_pos_emb = self.module.rotary_pos_emb

    def weight_module(self):
        return self.module.embedding


class FinalNormAdapter(BlockAdapter):
    """ParallelTransformer forward 中 self.final_norm 相关部分"""

    @staticmethod
    def origin_forward(obj, **kwargs):
        model_hidden_states = kwargs.get('hidden_states', None)
        model_hidden_states = obj.final_norm(model_hidden_states)

        return model_hidden_states

    def get_output_name(self):
        return ['hidden_states']

    def copy_method_module(self, other):
        other.final_norm = self.module.final_norm

    def weight_module(self):
        return self.module.final_norm


class LossAdapter(BlockAdapter):
    """modellink.model.GPTModel"""

    @staticmethod
    def origin_forward(obj, **kwargs):
        model_input_ids = kwargs.get('input_ids', None)
        model_position_ids = kwargs.get('position_ids', None)
        model_attention_mask = kwargs.get('attention_mask', None)
        model_lm_output = kwargs.get('lm_output', None)
        model_retriever_input_ids = kwargs.get('retriever_input_ids', None)
        model_retriever_model_position_ids = kwargs.get('retriever_position_ids', None)
        model_retriever_attn_mask = kwargs.get('retriever_attn_mask', None)
        model_labels = kwargs.get('labels', None)
        model_tokentype_ids = kwargs.get('tokentype_ids', None)
        model_inference_params = kwargs.get('inference_params', None)

        output = post_language_model_processing(
            model_lm_output, model_labels,
            # 此处不进行判断 而直接输入该形状匹配的内容
            obj.logit_weights,
            obj.parallel_output,
            obj.fp16_lm_cross_entropy)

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
