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

import os
import re
import time
import shutil
import filecmp
from .compare.graph_comparator import GraphComparator
from .utils import GraphConst
from .builder.graph_builder import GraphBuilder
from ...core.utils import print_info_log
from ...core.file_check_util import FileOpen, create_directory


def compare_graph(dump_path_n, dump_path_b, out_path):
    # 对两个数据进行构图
    construct_path_n = os.path.join(dump_path_n, GraphConst.CONSTRUCT_FILE)
    construct_path_b = os.path.join(dump_path_b, GraphConst.CONSTRUCT_FILE)
    data_path_n = os.path.join(dump_path_n, GraphConst.DUMP_FILE)
    data_path_b = os.path.join(dump_path_b, GraphConst.DUMP_FILE)
    graph_n = GraphBuilder.build(construct_path_n, data_path_n, 'TestNet')
    graph_b = GraphBuilder.build(construct_path_b, data_path_b, 'TestNet')
    # 基于graph、stack和data进行比较
    stack_path = os.path.join(dump_path_n, GraphConst.STACK_FILE)
    graph_comparator = GraphComparator([graph_n, graph_b], [data_path_n, data_path_b], stack_path, out_path)
    graph_comparator.compare()
    output_path = os.path.join(out_path, 'compare.vis')
    GraphBuilder.to_json(output_path, graph_n, graph_b, graph_comparator.ma.get_tool_tip())


def build_graph(dump_path, out_path):
    construct_path = os.path.join(dump_path, GraphConst.CONSTRUCT_FILE)
    data_path = os.path.join(dump_path, GraphConst.DUMP_FILE)
    output_path = os.path.join(out_path, 'build.vis')
    graph = GraphBuilder.build(construct_path, data_path, 'TestNet')
    GraphBuilder.to_json(output_path, graph)


def run_st(data_path):
    start_time = time.time()
    run_bench(data_path, 'output2')
    end_time = time.time()
    print_info_log(f'run_st time cost: {end_time - start_time}')
    # 比较output2的结果和output1 的bench结果差距
    for data_dir in os.listdir(data_path):
        data_dir = os.path.join(data_path, data_dir)
        if not os.path.isdir(data_dir):
            continue
        output1 = os.path.join(data_dir, 'output1')
        output2 = os.path.join(data_dir, 'output2')
        files = ['build.vis', 'compare.vis']
        for vis_file in files:
            file1 = os.path.join(output1, vis_file)
            file2 = os.path.join(output2, vis_file)
            result = filecmp.cmp(file1, file2)
            if result:
                print_info_log('pass ' + file1)
            else:
                print_info_log('not pass ' + file1)


def run_bench(data_path, output_dir):
    for data_dir in os.listdir(data_path):
        data_dir = os.path.join(data_path, data_dir)
        if not os.path.isdir(data_dir):
            continue
        run_data_path = os.path.join(data_dir, 'data')
        output_path = os.path.join(data_dir, output_dir)
        if os.path.exists(output_path):
            shutil.rmtree(output_path)
        create_directory(output_path)
        build_graph(run_data_path, output_path)
        compare_graph(run_data_path, run_data_path, output_path)
