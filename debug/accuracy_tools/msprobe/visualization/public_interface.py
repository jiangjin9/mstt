# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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
import json
import time
from dataclasses import dataclass

from msprobe.core.common.log import logger, BaseLogger
from msprobe.visualization.utils import ParallelParam, ProcessInfo, get_log_msg_wrapper
from msprobe.visualization.graph_service import _graph_service_command

# 记录error日志，给前端展示
BaseLogger.error = get_log_msg_wrapper(BaseLogger.error)


@dataclass
class GraphArgs:
    npu_path: str = None
    bench_path: str = None
    output_path: str = None
    is_print_compare_log: bool = True
    layer_mapping: str = None
    framework: str = None
    overflow_check: bool = False
    fuzzy_match: bool = False
    parallel_param_n: ParallelParam = None
    parallel_param_b: ParallelParam = None


def build_or_compare_graph(args: GraphArgs):
    ProcessInfo.reset()
    input_param = {
        'npu_path': args.npu_path,
        'bench_path': args.bench_path,
        'is_print_compare_log': args.is_print_compare_log
    }
    parallel_merge = False
    parallel_params = None
    if args.parallel_param_n:
        parallel_merge = True
        merge_dict = {
            "npu": {
                "rank_size": args.parallel_param_n.rank_size,
                "tp": args.parallel_param_n.tp,
                "pp": args.parallel_param_n.pp,
                "vpp": args.parallel_param_n.vpp,
                "order": args.parallel_param_n.order
            },
        }
        if args.parallel_param_b:
            merge_dict["bench"] = {
                "rank_size": args.parallel_param_b.rank_size,
                "tp": args.parallel_param_b.tp,
                "pp": args.parallel_param_b.pp,
                "vpp": args.parallel_param_b.vpp,
                "order": args.parallel_param_b.order
            }
        input_param["parallel_merge"] = merge_dict
    args.input_param = input_param
    args.parallel_params = parallel_params
    args.parallel_merge = parallel_merge
    try:
        _graph_service_command(args)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
    finally:
        ProcessInfo.update_process_running(False)


def get_process_info(proc, process):
    try:
        while True:
            line = proc.stdout.readline()
            if line == '':
                if proc.poll() is not None:
                    break
            else:
                line = line.strip()
                if 'PROGRESS: ' in line:
                    line = line.split('PROGRESS: ')[-1]
                    info_dict = json.loads(line)
                    process.current_progress = info_dict.get('current_progress')
                    process.process_running = info_dict.get('process_running')
                    process.error_msg = info_dict.get('error_msg')
            time.sleep(0.1)
    finally:
        proc.stdout.close()
