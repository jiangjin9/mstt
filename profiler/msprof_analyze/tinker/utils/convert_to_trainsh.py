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

from tinker.utils.logger import LOGGER
from tinker.utils.utils import extract_between, del_line, read_file, write_lines
from tinker.utils.script_template import chatglm3_script, codellama_scripts, qwen15_7b_script, qwen15_32b_script, modelarts_multinodes_scripts

modelnamesize_to_scripts = {
    "chatglm3-6B": chatglm3_script,
    "chatglm3-6b": chatglm3_script,
    "codellama-34B": codellama_scripts,
    "codellama-34b": codellama_scripts,
    "qwen15-7b": qwen15_7b_script,
    "qwen15-7B": qwen15_7b_script,
    "qwen15-32b": qwen15_32b_script,
    "qwen15-32B": qwen15_32b_script
}


def can_convert_to_trainsh(args):
    return f'{args.model_name}-{args.model_size}' in modelnamesize_to_scripts


def convert_batch_plans_to_trainshs(args, config: tuple, trace_flag: bool, config_rank: int):
    global modelarts_multinodes_scripts

    pa, cma, pp, tc, mc, num_layer_list, _, _ = config
    split = ",".join(map(str, num_layer_list))
    info_text = f'time{tc / 1000:.3f}_mem{mc:.2f}'
    tp = pa.tp
    mbs = pa.mbs
    gbs = args.global_batch_size
    seq = args.seq_length
    sp = pa.sp
    zero1 = cma['zero']
    rc = cma['recompute']

    model_name_model_size = "{}-{}".format(args.model_name, args.model_size)
    original_script = modelnamesize_to_scripts[model_name_model_size]

    if args.model_name == "codellama" or model_name_model_size in ["qwen15-32b", "qwen15-32B"]:
        pass
    else:
        modelarts_multinodes_scripts = "\n".join(
            ["        " + line for line in modelarts_multinodes_scripts.splitlines()])

    modified_script = original_script.format(modelarts_multinodes_scripts, tp, pp, mbs, gbs, seq, split,
                                             seq, tp, pp, sp, zero1, mbs, gbs, split.replace(",", "_"), rc, info_text,
                                             seq, tp, pp, sp, zero1, mbs, gbs, split.replace(",", "_"), rc, info_text)

    if sp:
        modified_script = modified_script.replace(
            "--use-flash-attn \\", "--use-flash-attn \\\n    --sequence-parallel \\")
    if zero1:
        modified_script = modified_script.replace(
            "--use-flash-attn \\", "--use-flash-attn \\\n    --use-distributed-optimizer \\")
    if rc:
        modified_script = modified_script.replace("$OUTPUT_ARGS \\", "$OUTPUT_ARGS \\\n    $RECfull_ARGS \\")
    if trace_flag:
        modified_script = modified_script.replace("$OUTPUT_ARGS \\", "$OUTPUT_ARGS \\\n    $PROFILE_ARGS \\")

    # 将修改后的内容写入一个新的.sh文件
    trainsh_path = "{}/{}-{}-rank{}_seq{}_tp{}pp{}_sp{}zero1{}_mbs{}gbs{}_{}_rc{}_{}.sh".format(
        args.config_save_path, args.model_name, args.model_size, config_rank,
        seq, tp, pp, sp, zero1, mbs, gbs, split.replace(",", "_"), rc, info_text,
    )
    with open(trainsh_path, "w") as file:
        file.write(modified_script)


def convert_to_train_script(args, config: tuple, config_rank: int, pretrain_script):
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
    trainsh_path = (f"{args.config_save_path}/{args.model_name}-{args.model_size}-rank{config_rank}_seq{args.seq_length}_tp"
                    f"{strategy.tp}pp{strategy.pp}_sp{strategy.sp}zero1{strategy.zero}_mbs"
                    f"{strategy.mbs}gbs{strategy.gbs}_{split_params}_rc{strategy.rc}_{info_text}"
                    f".sh")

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
                              '--overlap-param-gather ']

    params_need_to_append = [f'--tensor-model-parallel-size {strategy_param.tp} \\',
                             f'--micro-batch-size {strategy_param.mbs} \\',
                             f'--global-batch-size {strategy_param.gbs} \\',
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


def _pre_process(args, config: tuple):
    AllParams = namedtuple('AllParams', ['split', 'tp', 'mbs', 'gbs', 'seq', 'sp', 'zero1', 'rc', 'pp'])
    pa, cma, pp, tc, mc, num_layer_list, _, _ = config
    split = ",".join(map(str, num_layer_list))
    tp = pa.tp
    mbs = pa.mbs
    gbs = args.global_batch_size
    seq = args.seq_length
    sp = pa.sp
    zero1 = cma['zero']
    rc = cma['recompute']
    params = AllParams(split, tp, mbs, gbs, seq, sp, zero1, rc, pp)
    return params
