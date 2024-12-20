#!/bin/bash

export CUDA_DEVICE_MAX_CONNECTIONS=1
export PYTORCH_NPU_ALLOC_CONF=expandable_segments:True

GPUS_PER_NODE=${GPUS_PER_NODE:-8}
MASTER_ADDR=${MASTER_ADDR:-"192.168.0.1"}
MASTER_PORT=${MASTER_PORT:-6000}
NNODES=${NNODES:-2}
NODE_RANK=${NODE_RANK:-0}
WORLD_SIZE=$(($GPUS_PER_NODE*$NNODES))

CKPT_SAVE_DIR=${CKPT_SAVE_DIR:-"./ckpt/llama-2-7b"}
CKPT_LOAD_DIR=${CKPT_LOAD_DIR:-"./model_weights/llama-2-7b-legacy"}
TOKENIZER_MODEL=${TOKENIZER_MODEL:-"./model_from_hf/llama-2-7b-hf/tokenizer.model"}
DATA_PATH=${DATA_PATH:-"./dataset/enwiki_text_document"}

TP=${TP:-2}
PP=${PP:-4}

# Result directory
OUTPUT_DIR=${OUTPUT_DIR:-"./result/precheck/llama2-1129-2130"}

PROF_NODE_RES_DIR="$OUTPUT_DIR/node_prof_save_dir"
LOG_FILE="$OUTPUT_DIR/precheck.log"

# Check if profiling output directory exists before running training
# This prevents starting a long training job if the directory is missing
if [ ! -d "$OUTPUT_DIR" ]; then
    echo "Error: Result directory $OUTPUT_DIR does not exist." \
         "Please create the directory before running training" \
         "(in ${BASH_SOURCE[0]})" >&2
    exit 1
fi

# Get the directory of the current script and cd into it
# SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
# echo "Script directory: $SCRIPT_DIR"
# cd "$SCRIPT_DIR"
# echo "Changed working directory to: $(pwd)"


DISTRIBUTED_ARGS="
    --nproc_per_node $GPUS_PER_NODE \
    --nnodes $NNODES \
    --node_rank $NODE_RANK \
    --master_addr $MASTER_ADDR \
    --master_port $MASTER_PORT
"

GPT_ARGS="
    --tensor-model-parallel-size ${TP} \
    --pipeline-model-parallel-size ${PP} \
    --sequence-parallel \
    --num-layers 32 \
    --hidden-size 4096 \
    --ffn-hidden-size 11008 \
    --num-attention-heads 32 \
    --tokenizer-type Llama2Tokenizer \
    --tokenizer-model ${TOKENIZER_MODEL} \
    --seq-length 4096 \
    --max-position-embeddings 4096 \
    --micro-batch-size 1 \
    --global-batch-size 256 \
    --make-vocab-size-divisible-by 1 \
    --lr 1.25e-6 \
    --train-iters 5 \
    --lr-decay-style cosine \
    --untie-embeddings-and-output-weights \
    --disable-bias-linear \
    --attention-dropout 0.0 \
    --init-method-std 0.01 \
    --hidden-dropout 0.0 \
    --position-embedding-type rope \
    --normalization RMSNorm \
    --use-fused-rmsnorm \
    --swiglu \
    --use-flash-attn \
    --no-masked-softmax-fusion \
    --attention-softmax-in-fp32 \
    --min-lr 1.25e-7 \
    --weight-decay 1e-1 \
    --lr-warmup-fraction 0.01 \
    --clip-grad 1.0 \
    --adam-beta1 0.9 \
    --initial-loss-scale 65536 \
    --adam-beta2 0.95 \
    --no-gradient-accumulation-fusion \
    --no-load-optim \
    --no-load-rng \
    --use-distributed-optimizer \
    --use-fused-swiglu \
    --use-fused-rotary-pos-emb \
    --overlap-grad-reduce \
    --bf16"

DATA_ARGS=" \
    --data-path $DATA_PATH \
    --split 949,50,1"

PROFILE_ARGS=" \
    --profile \
    --profile-step-start 2 \
    --profile-step-end 4 \
    --profile-ranks -1 \
    --profile-level level0 \
    --profile-with-cpu \
    --profile-save-path $PROF_NODE_RES_DIR"

OUTPUT_ARGS=" \
    --log-interval 1 \
    --save-interval 10000 \
    --eval-interval 1000 \
    --eval-iters 0"

# Add precheck arguments
# PRECHECK_ARGS=" \
#     --do_precheck"

torchrun $DISTRIBUTED_ARGS pretrain_gpt.py \
    $GPT_ARGS \
    $DATA_ARGS \
    $OUTPUT_ARGS \
    $PROFILE_ARGS \
    --distributed-backend nccl \
    --load $CKPT_LOAD_DIR \
    --save $CKPT_SAVE_DIR \
    | tee $LOG_FILE
