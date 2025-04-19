from megatron.core.transformer.transformer_layer import TransformerLayer
from megatron.core.transformer.identity_op import IdentityOp
from megatron.core.utils import make_viewless_tensor

class YOCOTransformerLayer(TransformerLayer):

    def forward(
        self,
        hidden_states,
        attention_mask,
        context=None,
        context_mask=None,
        rotary_pos_emb=None,
        inference_params=None,
        packed_seq_params=None,
    ):
        # hidden_states: [s, b, h]

        # Residual connection.
        residual = hidden_states

        if not isinstance(self.self_attention, IdentityOp):
            # Optional Input Layer norm
            input_layernorm_output = self.input_layernorm(hidden_states)

            # Self attention.
            self_attn_output, bias, context = self.self_attention(
                input_layernorm_output,
                attention_mask=attention_mask,
                inference_params=inference_params,
                rotary_pos_emb=rotary_pos_emb,
                packed_seq_params=packed_seq_params,
                # TODO: define return_kv in layer config
                return_kv=self.submodules_config.self_attention.submodules.return_kv,
            )

            with self.bias_dropout_add_exec_handler():
                hidden_states = self.self_attn_bda(self.training, self.config.bias_dropout_fusion)(
                    (self_attn_output, bias), residual, self.hidden_dropout
                )

        # Residual connection.
        residual = hidden_states

        if not isinstance(self.cross_attention, IdentityOp):
            # Optional Layer norm after self-attention
            pre_cross_attn_layernorm_output = self.pre_cross_attn_layernorm(hidden_states)

            # Cross attention. skip IdentityOp for keeping the context in attention_output_with_bias
            cross_attn_output, bias, _ = self.cross_attention(
                pre_cross_attn_layernorm_output,
                attention_mask=context_mask,
                key_value_states=context,
                inference_params=inference_params,
                rotary_pos_emb=rotary_pos_emb,
            )

            with self.bias_dropout_add_exec_handler():
                hidden_states = self.cross_attn_bda(self.training, self.config.bias_dropout_fusion)(
                    (cross_attn_output, bias), residual, self.hidden_dropout
                )

        # Residual connection.
        residual = hidden_states

        # Optional Layer norm post the cross-attention.
        pre_mlp_layernorm_output = self.pre_mlp_layernorm(hidden_states)

        # MLP.
        mlp_output_with_bias = self.mlp(pre_mlp_layernorm_output)

        with self.bias_dropout_add_exec_handler():
            hidden_states = self.mlp_bda(self.training, self.config.bias_dropout_fusion)(
                mlp_output_with_bias, residual, self.hidden_dropout
            )

        output = make_viewless_tensor(
            inp=hidden_states, requires_grad=hidden_states.requires_grad, keep_graph=True
        )

        return output, context