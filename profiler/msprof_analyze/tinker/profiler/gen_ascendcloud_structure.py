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
"""
"""
import argparse
import os
import re
import sys


sys.path.append("./")
from tinker.utils.logger import LOGGER
from tinker.profiler.gen_model_structure import DEL_PARAM_IN_GPT_ARGS
from tinker.utils.utils import read_file, extract_line, extract_line_ignore_blank, extract_between, del_line, \
    del_content, write_lines


def parse_user_args():
    parser = argparse.ArgumentParser(description="A script argument parser.")
    parser.add_argument('-i', '--input-path', help='input path, like xxx\llm_train\AscendSpeed\scripts', required=True)
    parser.add_argument('-m', '--model-name', help='the model name.', required=True)
    parser.add_argument('-s', '--model-size', help='the model size.', required=True)
    parser.add_argument('-d', '--dest-path', help='output path', default=os.path.dirname(os.path.abspath(__file__)))
    return parser.parse_args()


def get_input_files(args):
    input_path = args.input_path
    # 源文件1
    pipeline_file = os.path.join(input_path, 'obs_pipeline.sh')

    model_size = re.findall(r'\d+', args.model_size)[0]
    model_dir = os.path.join(input_path, args.model_name)
    model_dir_files = os.listdir(model_dir)

    # 源文件2
    pretrain_file_name = f'0_pl_pretrain_{model_size}b.sh'
    exists_pretrain_file = None
    for model_dir_file in model_dir_files:
        if pretrain_file_name == model_dir_file.lower():
            exists_pretrain_file = model_dir_file
            break
    if exists_pretrain_file is None:
        raise RuntimeError(f'cannot find pretrain_file: {pretrain_file_name} in {model_dir}')
    pretrain_file = os.path.join(model_dir, exists_pretrain_file)

    # 源文件3
    training_file = os.path.join(model_dir, '3_training.sh')

    try:
        pipeline_file_content, pretrain_file_content, training_file_content = (
            read_file(pipeline_file), read_file(pretrain_file),
            read_file(training_file))
    except RuntimeError as exception:
        LOGGER.error(f'check if files exist: {pipeline_file}, {pretrain_file}, {training_file}')
        raise RuntimeError from exception

    return pipeline_file_content, pretrain_file_content, training_file_content


def _get_gpt_args(training_file_content):
    judge_part = extract_between('if', 'fi', training_file_content)
    splitlines = judge_part.splitlines()

    start_key_word = f'{args.model_name}-{model_size}b'

    start_line_idx = None
    end_line_idx = None
    for i, splitline in enumerate(splitlines):
        if start_key_word.lower() in splitline.lower():
            # i 为起始行号
            start_line_idx = i
            break

    if start_line_idx is None:
        raise RuntimeError(f'cannot find key word: {start_key_word} in file')

    end_key_word = '"'
    for j in range(start_line_idx + 1, len(splitlines)):
        splitline = splitlines[j]
        if end_key_word in splitline and 'model_args' not in splitline:
            end_line_idx = j
            break

    if end_line_idx is None:
        raise RuntimeError(f'cannot find key word pair: {start_key_word} ... {end_key_word} in file')

    model_args = '\n'.join(splitlines[start_line_idx:end_line_idx])

    gpt_args = []

    gpt_args_part1 = extract_line_ignore_blank('--', model_args)

    if gpt_args_part1 is None:
        raise RuntimeError('cannot find megatron options.')

    other_args = extract_between('fi', 'if', training_file_content)

    other_args = del_content('DISTRIBUTED_ARGS', '"', other_args)

    gpt_args_part2 = extract_line_ignore_blank('--', other_args)

    gpt_args.extend(gpt_args_part1)

    gpt_args.extend(gpt_args_part2)

    gpt_args = '\n'.join(gpt_args)

    del_params = ['--log', '--eval', '--data']

    del_params.extend(DEL_PARAM_IN_GPT_ARGS)

    gpt_args = del_line(del_params, gpt_args)

    args_splitlines = gpt_args.splitlines()

    head = 'GPT_ARGS="'
    tail = '"'
    args_splitlines.insert(0, head)

    args_splitlines.append(tail)

    return args_splitlines


def gen_model_structure_content(source_files, args, model_size):
    # 0. 硬编码obs_pipeline.sh文件夹里L51~L63行
    # 1. 按model_name找文件夹（./llm_train\AscendSpeed\scripts/model_name）
    # 2. 按model_size定位0_pl_pretrain_xxb.sh文件
    # 3. 从0_pl_pretrain_xxb.sh提取所有export
    # 4. 从3_training.sh提取对应model_size下if分支的所有命令行参数
    # 5. 从3_training.sh提取所有不在if中的命令行参数，其中命令行参数剔除逻辑与以前相同
    # 6. 提到的命令行参数全扔进GPT_ARGS里
    # 7. 按照模型名称，去直接指定TOKENIZER_PATH
    # 其中export内容全放在最上面

    # 1 提取 obs_pipeline.sh 文件中的 L51~L63行
    pipeline_file_content, pretrain_file_content, training_file_content = source_files
    between = extract_between('source', 'if', pipeline_file_content)
    pipeline_reserved = extract_line('export', between)

    # 2 提取 0_pl_pretrain_xxb.sh 文件中的所有export（目前特殊处理Qwen2 7b）
    if 'Qwen2'.lower() == args.model_name and model_size == '7':
        pretrain_file_content = del_line(['ORIGINAL_HF_WEIGHT='], pretrain_file_content)
        pretrain_reserved = extract_line('export', pretrain_file_content)
        pretrain_reserved.insert(0, 
                            'export ORIGINAL_HF_WEIGHT=/home/ma-user/work/modellink-resources/model_from_hf/Qwen2-7B')
    else:
        pretrain_reserved = extract_line('export', pretrain_file_content)

    # 3 提取 3_training.sh 文件中 的gpt_args
    gpt_args_reserved = _get_gpt_args(training_file_content)

    tokenizer_path = 'TOKENIZER_PATH=${ORIGINAL_HF_WEIGHT}'

    file_output_content = []
    file_output_content.extend(pipeline_reserved)
    file_output_content.extend(pretrain_reserved)
    file_output_content.append(tokenizer_path)
    file_output_content.extend(gpt_args_reserved)

    return file_output_content


if __name__ == '__main__':
    # 解析 AscendSpeed 文件夹
    args = parse_user_args()

    # 生成文件路径
    source_files = get_input_files(args)

    # 查找0_pl_pretrain_xxb.sh文件、 3_training.sh

    model_size = re.findall(r'\d+', args.model_size)[0]

    # 生成结果
    content = gen_model_structure_content(source_files, args, model_size)

    # 存文件
    output_file = f'{args.dest_path}/ascendcloud_model_{args.model_name}_{model_size}b.sh'
    write_lines(content, output_file)
