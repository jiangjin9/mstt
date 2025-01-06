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

chatglm3_script = """#!/bin/bash
# source /home/ma-user/Ascend/ascend-toolkit/set_env.sh
export CUDA_DEVICE_MAX_CONNECTIONS=1  # modellink自带
export PYTORCH_NPU_ALLOC_CONF=expandable_segments:True  # modellink自带

CURRENT_PATH=$(pwd)
# Checking if the current path contains 'ma-user'
if [[ $CURRENT_PATH == *"ma-user"* ]]; then
    if [[ $CURRENT_PATH == *"modelarts"* ]]; then
        cd $MA_WORKING_DIR/modellink-ref/modellink-1.1/MindSpeed
        pip install -e .
        cd $MA_WORKING_DIR
        DATA_PATH="$MA_WORKING_DIR/dataset/chatglm3_6b_hf/alpaca_text_document"
        TOKENIZER_PATH="$MA_WORKING_DIR/model_from_hf/chatglm3_6b_hf/"
        {}
    else
        DATA_PATH="/home/ma-user/work/modellink-resources/dataset/chatglm3_6b_hf/alpaca_text_document"
        TOKENIZER_PATH="/home/ma-user/work/modellink-resources/model_from_hf/chatglm3_6b_hf"
        ROOT_DIR=`pwd`/..
        NPUS_PER_NODE=8
        MASTER_ADDR=localhost
        MASTER_PORT=6001
        NNODES=1
        NODE_RANK=0
        WORLD_SIZE=$((NPUS_PER_NODE*$NNODES))
    fi
else
    DATA_PATH="$ML_MODEL_PATH/dataset/chatglm3_6b_hf/alpaca_text_document"
    TOKENIZER_PATH="$ML_MODEL_PATH/model_from_hf/chatglm3_6b_hf/"
    ROOT_DIR=`pwd`/..
    NPUS_PER_NODE=8
    MASTER_ADDR=localhost
    MASTER_PORT=6001
    NNODES=1
    NODE_RANK=0
    WORLD_SIZE=$((NPUS_PER_NODE*$NNODES))
fi
RUN_TYPE="fulltrain"
#设置前后脚本工作目录
OUTPUT_SAVE_DIR=$ROOT_DIR/saved_dir_for_output/$RUN_TYPE
# plog 日志目录
export ASCEND_PROCESS_LOG_PATH=$OUTPUT_SAVE_DIR/plog/rank_$NODE_RANK
echo "plog path: $ASCEND_PROCESS_LOG_PATH"
export PYTHONPATH="$CURRENT_PATH:$PYTHONPATH"

TP={}
PP={}
MBS={}
GBS={}
SEQ={}
SPLIT={}

DISTRIBUTED_ARGS="
    --nproc_per_node $NPUS_PER_NODE \\
    --nnodes $NNODES \\
    --node_rank $NODE_RANK \\
    --master_addr $MASTER_ADDR \\
    --master_port $MASTER_PORT
"

GPT_ARGS="
    --use-flash-attn \\
    --num-layer-list $SPLIT \\
    --tensor-model-parallel-size $TP \\
    --pipeline-model-parallel-size $PP \\
    --num-layers 28 \\
    --hidden-size 4096 \\
    --ffn-hidden-size 13696 \\
    --num-attention-heads 32 \\
    --seq-length $SEQ \\
    --micro-batch-size $MBS \\
    --global-batch-size $GBS \\
    --max-position-embeddings 8192 \\
    --padded-vocab-size 65024 \\
    --make-vocab-size-divisible-by 1 \\
    --group-query-attention \\
    --num-query-groups 2 \\
    --disable-bias-linear \\
    --add-qkv-bias \\
    --position-embedding-type rope \\
    --use-partial-rope \\
    --normalization RMSNorm \\
    --use-fused-rmsnorm \\
    --swiglu \\
    --use-fused-swiglu \\
    --tokenizer-type PretrainedFromHF \\
    --tokenizer-name-or-path $TOKENIZER_PATH \\
    --lr 1e-6 \\
    --train-iters 15 \\
    --lr-decay-style cosine \\
    --untie-embeddings-and-output-weights \\
    --attention-dropout 0.0 \\
    --init-method-std 0.01 \\
    --hidden-dropout 0.0 \\
    --no-masked-softmax-fusion \\
    --attention-softmax-in-fp32 \\
    --min-lr 1e-8 \\
    --weight-decay 1e-1 \\
    --lr-warmup-fraction 0.01 \\
    --clip-grad 1.0 \\
    --adam-beta1 0.9 \\
    --initial-loss-scale 4096 \\
    --adam-beta2 0.95 \\
    --no-gradient-accumulation-fusion \\
    --no-load-optim \\
    --no-load-rng \\
    --fp16
"

DATA_ARGS="
    --data-path $DATA_PATH \\
    --split 949,50,1
"

OUTPUT_ARGS="
    --log-interval 1 \\
    --save-interval 2000 \\
    --eval-interval 1000 \\
    --eval-iters 10 \\
"

RECfull_ARGS="
    --recompute-granularity full \\
    --recompute-method uniform \\
    --recompute-num-layers 1 \\
"

PROFILE_ARGS="
    --profile \\
    --profile-step-start  10 \\
    --profile-step-end 12 \\
    --profile-ranks 0 1 2 3 4 5 6 7 \\
    --profile-level level1 \\
    --profile-with-cpu \\
    --profile-with-memory \\
    --profile-record-shapes \\
    --profile-save-path $OUTPUT_SAVE_DIR/chatglm3_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}/
"

python -m torch.distributed.launch $DISTRIBUTED_ARGS $CURRENT_PATH/modellink-ref/modellink-1.1/pretrain_gpt.py \\
    $GPT_ARGS \\
    $DATA_ARGS \\
    $OUTPUT_ARGS \\
    --jit-compile \\
    --distributed-backend nccl \\
    2>&1 | tee logs/train_chatglm3_6B_$(date '+%y%m%d-%H%M%S')_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}.log
"""

codellama_scripts = """#!/bin/bash
# export CUDA_DEVICE_MAX_CONNECTIONS=1  # modellink自带
# export PYTORCH_NPU_ALLOC_CONF=expandable_segments:False  # modellink自带

# source /usr/local/Ascend/ascend-toolkit/set_env.sh
# The number of parameters is not aligned
export LD_LIBRARY_PATH=/usr/local/lib:/usr/local/lib:/root/miniconda3/lib:$LD_LIBRARY_PATH
export CUDA_DEVICE_MAX_CONNECTIONS=1
export HCCL_CONNECT_TIMEOUT=7200      # 多机通信等待时间
export HCCL_EXEC_TIMEOUT=7200

export HCCL_ASYNC_ERROR_HANDLING=0   # Watchdog caught collective operation timeout
# 以下变量和性能优化相关
export WITHOUT_JIT_COMPILE=1  # 关闭jit_compile，modellink现在通过python的--传递，默认也是false
export HCCL_OP_BASE_FFTS_MODE_ENABLE=FALSE    # FFTS开关
export COMBINED_ENABLE=1              # pytorch Tensor 非连续转连续
# export MULTI_STREAM_MEMORY_REUSE=1    # Enable memory reuse in INF_NAN mode can reduce memory usage and achieve lossless performance
# export INF_NAN_MODE_ENABLE=1          # 解决算子遇到inf和NAN问题
export HCCL_IF_BASE_PORT=64321    # 系统默认占用以该端口起始的16个端口进行集群信息收集

cd $MA_WORKING_DIR/modellink-ref/modellink-1.1/MindSpeed
pip install -e .
cd $MA_WORKING_DIR
DATA_PATH="$MA_WORKING_DIR/dataset/CodeLlama-34B/alpaca_text_document"
TOKENIZER_MODEL="$MA_WORKING_DIR/model_from_hf/CodeLlama-34B/tokenizer.model"
{}

RUN_TYPE="fulltrain"
#设置前后脚本工作目录
OUTPUT_SAVE_DIR=$ROOT_DIR/saved_dir_for_output/$RUN_TYPE
# plog 日志目录
export ASCEND_PROCESS_LOG_PATH=$OUTPUT_SAVE_DIR/plog/rank_$NODE_RANK
echo "plog path: $ASCEND_PROCESS_LOG_PATH"
export PYTHONPATH="$CURRENT_PATH:$PYTHONPATH"

TP={}
PP={}
MBS={}
GBS={}
SEQ={}
SPLIT={}

DISTRIBUTED_ARGS="
    --nproc_per_node $NPUS_PER_NODE \\
    --nnodes $NNODES \\
    --node_rank $NODE_RANK \\
    --master_addr $MASTER_ADDR \\
    --master_port $MASTER_PORT
"
#     --use-mc2 \\
GPT_ARGS="
    --use-flash-attn \\
    --num-layer-list $SPLIT \\
    --no-shared-storage \\
    --tensor-model-parallel-size $TP \\
    --pipeline-model-parallel-size $PP \\
    --num-layers 48 \\
    --hidden-size 8192 \\
    --ffn-hidden-size 22016 \\
    --num-attention-heads 64 \\
    --tokenizer-type Llama2Tokenizer \\
    --tokenizer-model $TOKENIZER_MODEL \\
    --seq-length $SEQ \\
    --max-position-embeddings 16384 \\
    --micro-batch-size $MBS \\
    --global-batch-size $GBS \\
    --make-vocab-size-divisible-by 1 \\
    --lr 1.0e-7 \\
    --train-iters 50 \\
    --lr-decay-style cosine \\
    --untie-embeddings-and-output-weights \\
    --disable-bias-linear \\
    --attention-dropout 0.0 \\
    --init-method-std 0.01 \\
    --hidden-dropout 0.0 \\
    --position-embedding-type rope \\
    --normalization RMSNorm \\
    --use-fused-rmsnorm \\
    --use-fused-rotary-pos-emb \\
    --use-rotary-position-embeddings \\
    --use-fused-swiglu \\
    --swiglu \\
    --group-query-attention \\
    --num-query-groups 8 \\
    --no-masked-softmax-fusion \\
    --attention-softmax-in-fp32 \\
    --min-lr 1.0e-8 \\
    --weight-decay 1e-2 \\
    --lr-warmup-fraction 0.01 \\
    --clip-grad 1.0 \\
    --adam-beta1 0.9 \\
    --adam-beta2 0.999 \\
    --initial-loss-scale 8188.0 \\
    --no-gradient-accumulation-fusion \\
    --no-load-optim \\
    --no-load-rng \\
    --rotary-base 1000000 \\
    --vocab-size 32000 \\
    --bf16
"

DATA_ARGS="
    --data-path $DATA_PATH \\
    --split 100,0,0
"

OUTPUT_ARGS="
    --log-interval 1 \\
    --save-interval 2000 \\
    --eval-interval 2000 \\
    --eval-iters 0 \\
"

RECfull_ARGS="
    --recompute-granularity full \\
    --recompute-method uniform \\
    --recompute-num-layers 1 \\
"

PROFILE_ARGS="
    --profile \\
    --profile-step-start  10 \\
    --profile-step-end 12 \\
    --profile-ranks 0 1 2 3 4 5 6 7 \\
    --profile-level level1 \\
    --profile-with-cpu \\
    --profile-with-memory \\
    --profile-record-shapes \\
    --profile-save-path $OUTPUT_SAVE_DIR/codellama_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}/
"

CURRENT_PATH=$(pwd)
torchrun $DISTRIBUTED_ARGS $CURRENT_PATH/modellink-ref/modellink-1.1/pretrain_gpt.py \\
    $GPT_ARGS \\
    $DATA_ARGS \\
    $OUTPUT_ARGS \\
    --distributed-backend nccl \\
    | tee logs/train_codellama_34b_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}.log
"""

qwen15_7b_script = """#!/bin/bash
# source /home/ma-user/Ascend/ascend-toolkit/set_env.sh
export CUDA_DEVICE_MAX_CONNECTIONS=1  # modellink自带
export PYTORCH_NPU_ALLOC_CONF=expandable_segments:True  # modellink自带

CURRENT_PATH=$(pwd)
# Checking if the current path contains 'ma-user'
if [[ $CURRENT_PATH == *"ma-user"* ]]; then
    if [[ $CURRENT_PATH == *"modelarts"* ]]; then
        cd $MA_WORKING_DIR/modellink-ref/modellink-1.1/MindSpeed
        pip install -e .
        cd $MA_WORKING_DIR
        DATA_PATH="$MA_WORKING_DIR/dataset/qwen-15-32b-hf/alpaca_text_document"
        TOKENIZER_PATH="$MA_WORKING_DIR/model_from_hf/qwen-15-32b-hf/"
        {}
    else
        DATA_PATH="/home/ma-user/work/modellink-resources/dataset/qwen-15-32b-hf/alpaca_text_document"
        TOKENIZER_PATH="/home/ma-user/work/modellink-resources/model_from_hf/qwen-15-32b-hf"
        ROOT_DIR=`pwd`/..
        NPUS_PER_NODE=8
        MASTER_ADDR=localhost
        MASTER_PORT=6001
        NNODES=1
        NODE_RANK=0
        WORLD_SIZE=$((NPUS_PER_NODE*$NNODES))
    fi
else
    DATA_PATH="./dataset/Qwen1.5-32B/alpca_text_document"
    TOKENIZER_PATH="./model_from_hf/Qwen1.5-32B/"
    ROOT_DIR=`pwd`/..
    NPUS_PER_NODE=8
    MASTER_ADDR=localhost
    MASTER_PORT=6001
    NNODES=1
    NODE_RANK=0
    WORLD_SIZE=$((NPUS_PER_NODE*$NNODES))
fi
RUN_TYPE="fulltrain"
#设置前后脚本工作目录
OUTPUT_SAVE_DIR=$ROOT_DIR/saved_dir_for_output/$RUN_TYPE
# plog 日志目录
export ASCEND_PROCESS_LOG_PATH=$OUTPUT_SAVE_DIR/plog/rank_$NODE_RANK
echo "plog path: $ASCEND_PROCESS_LOG_PATH"
export PYTHONPATH="$CURRENT_PATH:$PYTHONPATH"

TP={}
PP={}
MBS={}
GBS={}
SEQ={}
SPLIT={}

DISTRIBUTED_ARGS="
    --nproc_per_node $NPUS_PER_NODE \\
    --nnodes $NNODES \\
    --node_rank $NODE_RANK \\
    --master_addr $MASTER_ADDR \\
    --master_port $MASTER_PORT
"

GPT_ARGS="
    --use-flash-attn \\
    --num-layer-list $SPLIT \\
    --tensor-model-parallel-size $TP \\
    --pipeline-model-parallel-size $PP \\
    --num-layers 32 \\
    --hidden-size 4096 \\
    --ffn-hidden-size 11008 \\
    --num-attention-heads 32 \\
    --tokenizer-type PretrainedFromHF \\
    --tokenizer-name-or-path $TOKENIZER_PATH \\
    --seq-length $SEQ \\
    --max-position-embeddings 8192 \\
    --micro-batch-size $MBS \\
    --global-batch-size $GBS \\
    --make-vocab-size-divisible-by 16 \\
    --padded-vocab-size 151936 \\
    --rotary-base 1000000 \\
    --lr 1.25e-6 \\
    --train-iters 15 \\
    --lr-decay-style cosine \\
    --untie-embeddings-and-output-weights \\
    --disable-bias-linear \\
    --attention-dropout 0.0 \\
    --init-method-std 0.01 \\
    --hidden-dropout 0.0 \\
    --position-embedding-type rope \\
    --normalization RMSNorm \\
    --use-fused-rmsnorm \\
    --swiglu \\
    --use-fused-rotary-pos-emb \\
    --use-rotary-position-embeddings \\
    --use-fused-swiglu \\
    --no-masked-softmax-fusion \\
    --attention-softmax-in-fp32 \\
    --min-lr 1.25e-7 \\
    --weight-decay 1e-1 \\
    --lr-warmup-fraction 0.01 \\
    --clip-grad 1.0 \\
    --adam-beta1 0.9 \\
    --adam-beta2 0.95 \\
    --add-qkv-bias \\
    --initial-loss-scale 4096 \\
    --no-gradient-accumulation-fusion \\
    --no-load-optim \\
    --no-load-rng \\
    --seed 42 \\
    --bf16
"

DATA_ARGS="
    --data-path $DATA_PATH \\
    --split 949,50,1
"

OUTPUT_ARGS="
    --log-interval 1 \\
    --save-interval 2000 \\
    --eval-interval 1000 \\
    --eval-iters 10 \\
"

RECfull_ARGS="
    --recompute-granularity full \\
    --recompute-method uniform \\
    --recompute-num-layers 1 \\
"

PROFILE_ARGS="
    --profile \\
    --profile-step-start  10 \\
    --profile-step-end 12 \\
    --profile-ranks 0 1 2 3 4 5 6 7 \\
    --profile-level level1 \\
    --profile-with-cpu \\
    --profile-with-memory \\
    --profile-record-shapes \\
    --profile-save-path $OUTPUT_SAVE_DIR/qwen15_7b_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}/
"

python -m torch.distributed.launch $DISTRIBUTED_ARGS $CURRENT_PATH/modellink-ref/modellink-1.1/pretrain_gpt.py \\
    $GPT_ARGS \\
    $DATA_ARGS \\
    $OUTPUT_ARGS \\
    --jit-compile \\
    --distributed-backend nccl \\
    | tee logs/train_qwen15_7b_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}.log
"""

qwen15_32b_script = """#!/bin/bash
# export CUDA_DEVICE_MAX_CONNECTIONS=1  # modellink自带
# export PYTORCH_NPU_ALLOC_CONF=expandable_segments:False  # modellink自带

# source /usr/local/Ascend/ascend-toolkit/set_env.sh
# The number of parameters is not aligned
export LD_LIBRARY_PATH=/usr/local/lib:/usr/local/lib:/root/miniconda3/lib:$LD_LIBRARY_PATH
export CUDA_DEVICE_MAX_CONNECTIONS=1
export HCCL_CONNECT_TIMEOUT=7200      # 多机通信等待时间
export HCCL_EXEC_TIMEOUT=7200

export HCCL_ASYNC_ERROR_HANDLING=0   # Watchdog caught collective operation timeout
# 以下变量和性能优化相关
export WITHOUT_JIT_COMPILE=1  # 关闭jit_compile，modellink现在通过python的--传递，默认也是false
export HCCL_OP_BASE_FFTS_MODE_ENABLE=FALSE    # FFTS开关
export COMBINED_ENABLE=1              # pytorch Tensor 非连续转连续
# export MULTI_STREAM_MEMORY_REUSE=1    # Enable memory reuse in INF_NAN mode can reduce memory usage and achieve lossless performance
# export INF_NAN_MODE_ENABLE=1          # 解决算子遇到inf和NAN问题
export HCCL_IF_BASE_PORT=64321    # 系统默认占用以该端口起始的16个端口进行集群信息收集

cd $MA_WORKING_DIR/modellink-ref/modellink-1.1/MindSpeed
pip install -e .
cd $MA_WORKING_DIR
DATA_PATH="$MA_WORKING_DIR/dataset/qwen-15-32b-hf/alpaca_text_document"
TOKENIZER_PATH="$MA_WORKING_DIR/model_from_hf/qwen-15-32b-hf/"
{}

RUN_TYPE="fulltrain"
#设置前后脚本工作目录
OUTPUT_SAVE_DIR=$ROOT_DIR/saved_dir_for_output/$RUN_TYPE
# plog 日志目录
export ASCEND_PROCESS_LOG_PATH=$OUTPUT_SAVE_DIR/plog/rank_$NODE_RANK
echo "plog path: $ASCEND_PROCESS_LOG_PATH"
export PYTHONPATH="$CURRENT_PATH:$PYTHONPATH"

TP={}
PP={}
MBS={}
GBS={}
SEQ={}
SPLIT={}

DISTRIBUTED_ARGS="
    --nproc_per_node $NPUS_PER_NODE \\
    --nnodes $NNODES \\
    --node_rank $NODE_RANK \\
    --master_addr $MASTER_ADDR \\
    --master_port $MASTER_PORT
"
#     --use-mc2 \\
GPT_ARGS="
    --use-flash-attn \\
    --num-layer-list $SPLIT \\
    --no-shared-storage \\
    --tensor-model-parallel-size $TP \\
    --pipeline-model-parallel-size $PP \\
    --num-layers 64 \\
    --hidden-size 5120 \\
    --ffn-hidden-size 27392 \\
    --num-attention-heads 40 \\
    --tokenizer-type PretrainedFromHF \\
    --tokenizer-name-or-path $TOKENIZER_PATH \\
    --seq-length $SEQ \\
    --max-position-embeddings 8192 \\
    --micro-batch-size $MBS \\
    --global-batch-size $GBS \\
    --make-vocab-size-divisible-by 1 \\
    --lr 1.25e-6 \\
    --train-iters 50 \\
    --lr-decay-style cosine \\
    --untie-embeddings-and-output-weights \\
    --disable-bias-linear \\
    --attention-dropout 0.0 \\
    --init-method-std 0.01 \\
    --hidden-dropout 0.0 \\
    --position-embedding-type rope \\
    --normalization RMSNorm \\
    --swiglu \\
    --use-fused-rmsnorm \\
    --use-fused-rotary-pos-emb \\
    --use-rotary-position-embeddings \\
    --use-fused-swiglu \\
    --no-masked-softmax-fusion \\
    --attention-softmax-in-fp32 \\
    --min-lr 1.25e-7 \\
    --weight-decay 1e-1 \\
    --lr-warmup-fraction 0.01 \\
    --clip-grad 1.0 \\
    --adam-beta1 0.9 \\
    --adam-beta2 0.95 \\
    --add-qkv-bias \\
    --initial-loss-scale 4096 \\
    --no-gradient-accumulation-fusion \\
    --no-load-optim \\
    --no-load-rng \\
    --bf16 \\
    --group-query-attention \\
    --num-query-groups 8 \\
    --rotary-base 1000000 \\
    --padded-vocab-size 152064 \\
"

DATA_ARGS="
    --data-path $DATA_PATH \\
    --split 100,0,0
"

OUTPUT_ARGS="
    --log-interval 1 \\
    --save-interval 2000 \\
    --eval-interval 2000 \\
    --eval-iters 0 \\
"

RECfull_ARGS="
    --recompute-granularity full \\
    --recompute-method uniform \\
    --recompute-num-layers 1 \\
"

PROFILE_ARGS="
    --profile \\
    --profile-step-start  10 \\
    --profile-step-end 12 \\
    --profile-ranks 0 1 2 3 4 5 6 7 \\
    --profile-level level1 \\
    --profile-with-cpu \\
    --profile-with-memory \\
    --profile-record-shapes \\
    --profile-save-path $OUTPUT_SAVE_DIR/qwen15_32b_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}/
"

CURRENT_PATH=$(pwd)
torchrun $DISTRIBUTED_ARGS $CURRENT_PATH/modellink-ref/modellink-1.1/pretrain_gpt.py \\
    $GPT_ARGS \\
    $DATA_ARGS \\
    $OUTPUT_ARGS \\
    --distributed-backend nccl \\
    | tee logs/train_qwen15_32b_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}.log
"""

modelarts_multinodes_scripts = """# 检测运行平台
if [[ -n "$VC_WORKER_HOSTS" ]]; then
    MASTER_HOST="$VC_WORKER_HOSTS"
    MASTER_ADDR="${VC_WORKER_HOSTS%%,*}"
    MASTER_PORT="6060"
    NNODES="$MA_NUM_HOSTS"
    NODE_RANK="$VC_TASK_INDEX"
    NPUS_PER_NODE="$MA_NUM_GPUS"
    export GLOO_SOCKET_IFNAME=eth0   # 多机之间使用gloo通信时需要指定网口名称，
    export TP_SOCKET_IFNAME=eth0     # 多机之间使用TP通信时需要指定网口名称
    export HCCL_SOCKET_IFNAME=eth0   # 多机之间使用HCCL通信时需要指定网口名称
elif [[ -n "$MA_VJ_NAME" ]]; then
    MASTER_HOST="${MA_VJ_NAME}-${MA_TASK_NAME}-0.${MA_VJ_NAME}:6060"
    MASTER_ADDR="${MASTER_HOST%%:*}"
    MASTER_PORT="${MASTER_HOST##*:}"
    NNODES="$MA_NUM_HOSTS"
    NODE_RANK="$VC_TASK_INDEX"
    NPUS_PER_NODE=${NPUS_PER_NODE:=8}
    WORLD_SIZE=$(($NPUS_PER_NODE*$NNODES))
    export GLOO_SOCKET_IFNAME=eth0   # 多机之间使用gloo通信时需要指定网口名称，
    export TP_SOCKET_IFNAME=eth0     # 多机之间使用TP通信时需要指定网口名称
    export HCCL_SOCKET_IFNAME=eth0   # 多机之间使用HCCL通信时需要指定网口名称
else
    MASTER_ADDR=${MASTER_ADDR:=$1}
    MASTER_PORT=6060
    NNODES=${NNODES:=$2}
    NODE_RANK=${NODE_RANK:=$3}
    NPUS_PER_NODE=${NPUS_PER_NODE:=8}
    WORLD_SIZE=$(($NPUS_PER_NODE*$NNODES))
    export GLOO_SOCKET_IFNAME=enp67s0f5   # 多机之间使用gloo通信时需要指定网口名称，
    export TP_SOCKET_IFNAME=enp67s0f5     # 多机之间使用TP通信时需要指定网口名称
    export HCCL_SOCKET_IFNAME=enp67s0f5   # 多机之间使用HCCL通信时需要指定网口名称
fi"""
