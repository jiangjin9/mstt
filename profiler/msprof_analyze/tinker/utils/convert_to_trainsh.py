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

# 定义原始脚本内容
from collections import namedtuple
from typing import Tuple

from tinker.search.data import Metrics, ParallelStrategy
from tinker.utils.utils import extract_between, del_line, write_lines


def convert_to_train_script(args, config: Tuple[ParallelStrategy, Metrics], config_rank: int, pretrain_script):
    """
    将tinker并行策略嵌入用户预训练脚本，若没有，则仅生成一个
    :param args: 用户参数
    :param config: tinker搜出的配置
    :param config_rank: 配置排序（按时间）
    :param pretrain_script: 用户的预训练脚本
    :return:
    """
    # 筛出并行策略参数
    strategy, metric = config
    # 格式化输出文件名
    info_text = f'time{metric.time_cost / 1000:.3f}_mem{metric.mem_cost:.2f}'
    split_params = strategy.num_layers.replace(',', '_')
    trainsh_path = (f"{args.config_save_path}/{args.model_name}-{args.model_size}-rank{config_rank}"
                    f"_seq{args.seq_length}_tp{strategy.tp}_pp{strategy.pp}_sp{strategy.sp}"
                    f"_distopt{strategy.zero}_mbs{strategy.mbs}_gbs{strategy.gbs}_L{split_params}_rc{strategy.rc}"
                    f"_{info_text}.sh")

    script_content = write_strategy_to_file(pretrain_script, strategy)

    # 写文件
    write_lines(script_content, trainsh_path)


def write_strategy_to_file(script: str, strategy_param):
    """
    替换用户脚本中的指定参数，若为空，则返回
    :param script:
    :param strategy_param:
    :return:
    """

    # 直接建两个分类
    params_need_to_deleted = ['--tensor-model-parallel-size ', '--micro-batch-size ', '--global-batch-size ',
                              '--sequence-parallel ', '--use-distributed-optimizer ', '--recompute-method ',
                              '--recompute-granularity ', '--recompute-num-layers ', '--pipeline-model-parallel-size ',
                              '--num-layer-list', '--context-parallel-size ', '--context-parallel-algo ',
                              '--ulysses-degree-in-cp ', '--cp-attention-mask-type ', '--use-cp-send-recv-overlap ',
                              '--kv-head-repeat-before-uly-alltoall ', '--num-layers-per-virtual-pipeline-stage ',
                              '--overlap-grad-reduce ', '--overlap-param-gather ']

    params_need_to_append = [f'--tensor-model-parallel-size {strategy_param.tp} \\',
                             f'--micro-batch-size {strategy_param.mbs} \\',
                             f'--global-batch-size {strategy_param.gbs} \\',
                             f'--overlap-grad-reduce \\',
                             f'--pipeline-model-parallel-size {strategy_param.pp} \\']

    if strategy_param.pp > 1:
        params_need_to_append.append(f'--num-layer-list {strategy_param.num_layers} \\')

    if strategy_param.sp:
        params_need_to_append.append('--sequence-parallel \\')

    if strategy_param.zero:
        params_need_to_append.append('--use-distributed-optimizer \\')

    if strategy_param.rc:
        params_need_to_append.append('--recompute-method uniform \\')
        params_need_to_append.append('--recompute-granularity full \\')
        params_need_to_append.append('--recompute-num-layers 1 \\')

    # 插入首部：
    format_params = ['    ' + value for value in params_need_to_append]

    tinker_strategy_params = '\n'.join(format_params)
    tinker_search_args_str = 'TINKER_SEARCH_ARGS'
    tinker_strategy_params = f"{tinker_search_args_str}=\"\n{tinker_strategy_params}\n\""

    # 直接删完
    res = del_line(params_need_to_deleted, script)

    # 往首行插入 TINKER_SEARCH_ARGS
    res = '\n'.join([tinker_strategy_params, res])

    # 找到 torchrun xxx .py 或 python xxx.py，以便插入tinker参数
    run_key_words = ['torchrun', 'python']
    hit_key_word = None

    # 先找一圈，找不到直接报错
    for run_key_word in run_key_words:
        cmd_content = extract_between(run_key_word, 'py', res)
        if cmd_content is not None:
            hit_key_word = run_key_word
            break

    if hit_key_word is None:
        # 可能是空白文件或者没以上 run_key_words 的脚本，直接返回
        return res.splitlines()

    num_skip_line = len(cmd_content.splitlines())
    hit_key_word_idx = -1
    res_lines = res.splitlines()
    for idx, line in enumerate(res_lines):
        if hit_key_word in line:
            hit_key_word_idx = idx
            break

    # 在行尾命令行处，加上tinker 的参数
    insert_idx = hit_key_word_idx + num_skip_line
    tinker_args_in_cmd = ''.join(['      ${', tinker_search_args_str, '} \\'])
    res_lines.insert(insert_idx, tinker_args_in_cmd)
    return res_lines