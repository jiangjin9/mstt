#! /bin/bash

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

if [[ $(pwd) == *"ma-user"* ]]; then
    source /home/ma-user/Ascend/ascend-toolkit/set_env.sh
fi

# 1. 命令行入参校验 若异常则提示检查`profile_space.py`
if [ "$#" -lt 7 ]; then
    echo "Error: Script profile.sh requires at least 7 arguments, but get $# arguments"
    echo "       Supposed arguments: model_name model_size exp_id num_npu profiled_data_path ml_version profiled_args"
    echo "       Please check TinkerScripter.run_config() in profile_space.py"
    exit 1
fi

MODEL_NAME = ${1}
MODEL_SIZE = ${2}
EXP_ID = ${3}
NPROC = ${4}
PROFILING_PATH = ${5}
#profiler 需要使用的训练框架版本信息
export ML_VERSION =${6}
TINKER_ARGS = ${7}
export IS_TUNE=${10:-0}
#可调节的profiler超参，目前看取3-10和10-40无影响
WARMUP_TIMES = 3
REPEAT_TIMES =10

echo "=====================================work on ${EXP_ID} ======================================="
#2. 允许在其他路径使用tinker

SCRIPT_DIR=$(dirname "$(realpath "$0")")
PROJECT_PATH=$(dirname $(dirname "$SCRIPT_DIR"))
export PYTHONPATH=$PROJECT_PATH:$PYTHONPATH

#临时适配路径，后续将优化路径的输入和对版本信息的使用
export ML_PATH="${PROJECT_PATH}/modellink-ref/modellink-${ML_VERSION}"
echo "profiler used ml_path: ${ML_PATH}"


#3.分布式训练相关参数生成
find_free_port() {
  local port=7000
  while netstat -an | grep -q "$port"; do
    port=$((port + 1))
  done
  echo $port
}

NNODES=1
NODE_RANK=0
MASTER_ADDR=localhost
MASTER_PORT=$(find_free_port)
echo 使用端口 $MASTER_PORT

DISTRIBUTED_ARGS="
    --nnodes ${NNODES} \
    --node_rank ${NODE_RANK} \
    --master_addr ${MASTER_ADDR} \
    --master_port ${MASTER_PORT} \
"

# 4.模型结构参数狡辩，读取模型结构命令行参数
ascend_model_script="$SCRIPT_DIR/ascendcloud_model_${1}_${2}.sh"
model_script="$SCRIPT_DIR/model_${MODEL_NAME}_${MODEL_SIZE}.sh"

# 检查脚本文件是否存在
if [ -f "$model_script" ]; then
    effect_script=$model_script
elif [ -f "$ascend_model_script" ]; then
    effect_script=$ascend_model_script
else
    echo "Error: Script '$model_script' or '$ascend_model_script' not found."
    exit 1
fi

# 待覆盖变量
GPT_ARGS=""

# 此脚本应使能GPT_ARGS的刷新
echo "source $effect_script"
source $effect_script

#4.整合入参 拉起训练
PROF_ARGS="
    --prof-path ${PROFILING_PATH} \
    --prof-model-name ${MODEL_NAME} \
    --prof-model-size ${MODEL_SIZE} \
    --prof-warmup-times ${WARMUP_TIMES} \
    --prof-repeat-times ${REPEAT_TIMES} \
"

SUMMARIZE_ARGS="
    ${PROF_ARGS}
    ${GPT_ARGS}
    ${TINKER_ARGS}
"
echo "
    torchrun ${DISTRIBUTED_ARGS} --nproc_per_node ${NPROC} $SCRIPT_DIR/block_profiler.py \
        ${SUMMARIZE_ARGS} \
        2>&1 | tee ${PROFILING_PATH}/profiling_${MODEL_NAME}_${EXP_ID}.log
"
torchrun ${DISTRIBUTED_ARGS} --nproc_per_node ${NPROC} $SCRIPT_DIR/block_profiler.py \
        ${SUMMARIZE_ARGS} \
        2>&1 | tee ${PROFILING_PATH}/profiling_${MODEL_NAME}_${EXP_ID}.log