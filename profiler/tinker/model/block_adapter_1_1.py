from contextlib import nullcontext

import torch

from megatron import core
from megatron.core import tensor_parallel
from megatron.legacy.model.gpt_model import post_language_model_processing
from tinker.megatron_patch.microbatches import get_num_microbatches
from tinker.model.block_adapter import BlockAdapter


class TransformerBlockAdapter(BlockAdapter):
    """parallel_transformer_forward"""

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
    
    @staticmethod
    def origin_forward(self, hidden_states=None, attention_mask=None,
                       encoder_output=None, enc_dec_attn_mask=None,
                       retriever_input=None,
                       retriever_output=None,
                       retriever_attn_mask=None,
                       inference_params=None,
                       rotary_pos_emb=None):
        # hidden_states: [s, b, h]

        #Checks.
        if inference_params:
            assert self.recompute_granularity is None, \
                'inference does not work with activation checkpointing'
            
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
                            assert len(hidden_states) == 2
                            hidden_states, retriever_output = hidden_states
                            forward_kwargs["retriever_output"] = retriever_output

                    # Skip counter update for eval and activation checkpointing
                    if torch.is_grad_enabled() and self.training:
                        self.microbatch_count += 1
            return hidden_states
        

class EmbeddingAdapter(BlockAdapter):
    """megatron.legacy.model.language_model.TransformerLanguageModel.forward"""

    def get_output_name(self):
        return ['encoder_input', 'rotary_pos_emb']
    
    def copy_method_module(self, other):
        other.embedding = self.module.embedding
        if other.use_rotary_position_embeddings:
            other.rotary_pos_emb = self.module.rotary_pos_emb

    def weight_module(self):
        return self.module.embedding
    
    @staticmethod
    def origin_forward(self, enc_input_ids=None, enc_position_ids=None, enc_attn_mask=None,
                       dec_input_ids=None, dec_position_ids=None, dec_attn_mask=None,
                       retriever_input_ids=None,
                       retriever_position_ids=None,
                       retriever_attn_mask=None,
                       enc_dec_attn_mask=None, tokentype_ids=None,
                       inference_params=None,
                       pooling_sequence_index=0,
                       enc_hidden_states=None, output_enc_hidden=False):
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
    

class FinalNormAdapter(BlockAdapter):
    """ParallelTransformer forward 中 self.final_norm 相关部分"""

    def get_output_name(self):
        return ['hidden_states']

    def copy_method_module(self, other):
        other.final_norm = self.module.final_norm

    def weight_module(self):
        return self.module.final_norm
    
    @staticmethod
    def origin_forward(self, hidden_states):
        hidden_states = self.final_norm(hidden_states)

        return hidden_states
    

class LossAdapter(BlockAdapter):
    """modellink.model.GPTModel"""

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
    
    @staticmethod
    def origin_forward(self, input_ids=None, position_ids=None, attention_mask=None, lm_output=None,
                       retriever_input_ids=None,
                       retriever_position_ids=None,
                       retriever_attn_mask=None,
                       labels=None, tokentype_ids=None, inference_params=None):
        output = post_language_model_processing(
            lm_output, labels,
            # 此处不进行判断 而直接输入该形状匹配的内容
            self.logit_weights,
            self.parallel_output,
            self.fp16_lm_cross_entropy)
        
        return output
    