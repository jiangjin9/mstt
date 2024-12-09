# Copyright (c) 2024, Huawei Technologies Co., Ltd.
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
from profiler.prof_common.additional_args_manager import AdditionalArgsManager


class SupportedScopes:

    # used for specify fourth-level commands and define the key of the result dict
    # the key defined bellow must be the same as value

    language = AdditionalArgsManager().language
    if language == "en":
        TIMELINE_FUSION_OPS = "timeline_fusion_ops"
        GRAPH = "graph"
        SLOW_RANK = "slow_rank"
        SLOW_LINK = "slow_link"
        COMMUNICATION_RETRANSMISSION_DETECTION = "communication_retransmission_analysis"
        PACKET = "packet_analysis"
        BANDWIDTH_CONTENTION_DETECTION = "bandwidth_contention_analysis"
        BYTE_ALIGNMENT_DETECTION = "byte_alignment_analysis"
        OVER_ALL = "over_all"
        ENVIRONMENT_VARIABLE_ANALYSIS = "environment_variable_analysis"
        DYNAMIC_SHAPE_ANALYSIS = "dynamic_shape_analysis"
        AICPU_ANALYSIS = "aicpu_analysis"
        BLOCK_DIM_ANALYSIS = "block_dim_analysis"
        OPERATOR_NO_BOUND_ANALYSIS = "operator_no_bound_analysis"
        TIMELINE_OP_DISPATCH = "timeline_op_dispatch"
        DATALOADER = "dataloader"
        SYNCBN = "syncbn"
        SYNCHRONIZE_STREAM = "synchronize_stream"
        FREQ_ANALYSIS = "freq_analysis"
        MEMORY = "memory"
        STAGE_COMPUTE = "stage_compute"
        GC_ANALYSIS = "gc_analysis"
        COMPARISON = "comparison"
    else:
        TIMELINE_FUSION_OPS = "融合算子"
        GRAPH = "图"
        SLOW_RANK = "慢节点"
        SLOW_LINK = "慢链路"
        COMMUNICATION_RETRANSMISSION_DETECTION = "通信重传分析"
        PACKET = "包分析"
        BANDWIDTH_CONTENTION_DETECTION = "带宽限制分析"
        BYTE_ALIGNMENT_DETECTION = "字节对齐分析"
        OVER_ALL = "总览"
        ENVIRONMENT_VARIABLE_ANALYSIS = "环境变量分析"
        DYNAMIC_SHAPE_ANALYSIS = "动态shape分析"
        AICPU_ANALYSIS = "aicpu分析"
        BLOCK_DIM_ANALYSIS = "AICore核数分析"
        OPERATOR_NO_BOUND_ANALYSIS = "算子瓶颈分析"
        TIMELINE_OP_DISPATCH = "调度"
        DATALOADER = "数据加载"
        SYNCBN = "batchnorm同步"
        SYNCHRONIZE_STREAM = "流同步"
        FREQ_ANALYSIS = "频率分析"
        MEMORY = "内存"
        STAGE_COMPUTE = "阶段计算"
        GC_ANALYSIS = "gc分析"
        COMPARISON = "对比"
