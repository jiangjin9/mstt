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

import os
import time
import threading
from copy import deepcopy
from dataclasses import dataclass
from multiprocessing import cpu_count, Pool, Manager
from typing import Callable, Optional

from tqdm import tqdm

from msprobe.core.common.file_utils import (check_file_type, create_directory, FileChecker,
                                            check_file_or_directory_path, load_json)
from msprobe.core.common.const import FileCheckConst, Const
from msprobe.core.common.utils import CompareException, get_dump_mode
from msprobe.visualization.compare.graph_comparator import GraphComparator
from msprobe.visualization.utils import GraphConst, check_directory_content, SerializableArgs, load_parallel_param, \
    sort_rank_number_strings, check_whether_parallel_merge, validate_parallel_param, get_step_or_rank_int, \
    monitor_progress, ProcessInfo
from msprobe.visualization.builder.graph_builder import GraphBuilder, GraphExportConfig, GraphInfo, BuildGraphTaskInfo
from msprobe.core.common.log import logger
from msprobe.visualization.graph.node_colors import NodeColors
from msprobe.core.compare.layer_mapping import generate_api_mapping_by_layer_mapping
from msprobe.core.compare.utils import check_and_return_dir_contents
from msprobe.core.common.utils import detect_framework_by_dump_json
from msprobe.visualization.graph.distributed_analyzer import DistributedAnalyzer
from msprobe.visualization.builder.graph_merger import GraphMerger
from msprobe.visualization.db_utils import post_process_db

current_time = time.strftime("%Y%m%d%H%M%S")
build_output_db_name = f'build_{current_time}.vis.db'
compare_output_db_name = f'compare_{current_time}.vis.db'
processes = max(int((cpu_count() + 1) // 4), 1)


def _compare_graph(graph_n: GraphInfo, graph_b: GraphInfo, input_param, args, pbar_info=None):
    dump_path_param = {
        'npu_json_path': graph_n.data_path,
        'bench_json_path': graph_b.data_path,
        'stack_json_path': graph_n.stack_path,
        'is_print_compare_log': input_param.get("is_print_compare_log", True)
    }
    mapping_dict = {}
    if args.layer_mapping:
        try:
            mapping_dict = generate_api_mapping_by_layer_mapping(graph_n.data_path, graph_b.data_path,
                                                                 args.layer_mapping)
        except Exception:
            logger.warning('The layer mapping file parsing failed, please check file format, mapping is not effective.')
    is_cross_framework = detect_framework_by_dump_json(graph_n.data_path) != \
                         detect_framework_by_dump_json(graph_b.data_path)
    if is_cross_framework and not args.layer_mapping:
        logger.error('The cross_frame graph comparison failed. '
                     'Please specify -lm or --layer_mapping when performing cross_frame graph comparison.')
        raise CompareException(CompareException.CROSS_FRAME_ERROR)

    graph_comparator = GraphComparator([graph_n.graph, graph_b.graph], dump_path_param, args, is_cross_framework,
                                       mapping_dict=mapping_dict, pbar_info=pbar_info)
    graph_comparator.compare()
    return graph_comparator


def _compare_graph_result(input_param, args, pbar_info=None):
    logger.info('Start building model graphs...')
    # 对两个数据进行构图
    graph_n = _build_graph_info(input_param.get('npu_path'), args, pbar_info=pbar_info)
    graph_b = _build_graph_info(input_param.get('bench_path'), args, pbar_info=pbar_info)
    logger.info('Model graphs built successfully, start comparing graphs...')
    # 基于graph、stack和data进行比较
    graph_comparator = _compare_graph(graph_n, graph_b, input_param, args, pbar_info=pbar_info)
    # 增加micro step标记
    micro_steps = graph_n.graph.paging_by_micro_step(graph_b.graph)
    # 开启溢出检测
    if args.overflow_check:
        graph_n.graph.overflow_check()
        graph_b.graph.overflow_check()

    return CompareGraphResult(graph_n.graph, graph_b.graph, graph_comparator, micro_steps)


def _export_compare_graph_result(args, result, pbar_info=None):
    graphs = [result.graph_n, result.graph_b]
    graph_comparator = result.graph_comparator
    micro_steps = result.micro_steps
    logger.info(f'Start exporting compare graph result, file name: {compare_output_db_name}...')
    output_db_path = os.path.join(args.output_path, compare_output_db_name)
    task = GraphConst.GRAPHCOMPARE_MODE_TO_DUMP_MODE_TO_MAPPING.get(graph_comparator.ma.compare_mode)
    export_config = GraphExportConfig(graphs[0], graphs[1], graph_comparator.ma.get_tool_tip(),
                                      NodeColors.get_node_colors(graph_comparator.ma.compare_mode), micro_steps, task,
                                      args.overflow_check, graph_comparator.ma.compare_mode, result.step, result.rank,
                                      args.step_list if hasattr(args, 'step_list') else [0],
                                      args.rank_list if hasattr(args, 'rank_list') else [0])
    try:
        GraphBuilder.to_db(output_db_path, export_config, pbar_info)
        logger.info(f'Exporting compare graph result successfully, the result file is saved in {output_db_path}')
        return ''
    except RuntimeError as e:
        logger.error(f'Failed to export compare graph result, file: {compare_output_db_name}, error: {e}')
        return compare_output_db_name


def _build_graph_info(dump_path, args, graph=None, pbar_info=None):
    construct_path = FileChecker(os.path.join(dump_path, GraphConst.CONSTRUCT_FILE), FileCheckConst.FILE,
                                 FileCheckConst.READ_ABLE).common_check()
    data_path = FileChecker(os.path.join(dump_path, GraphConst.DUMP_FILE), FileCheckConst.FILE,
                            FileCheckConst.READ_ABLE).common_check()
    stack_path = FileChecker(os.path.join(dump_path, GraphConst.STACK_FILE), FileCheckConst.FILE,
                             FileCheckConst.READ_ABLE).common_check()
    if not graph:
        graph = GraphBuilder.build(construct_path, data_path, stack_path, pbar_info=pbar_info)
    return GraphInfo(graph, construct_path, data_path, stack_path)


def _build_graph_result(dump_path, args, pbar_info=None):
    logger.info('Start building model graphs...')
    graph = _build_graph_info(dump_path, args, pbar_info=pbar_info).graph
    # 增加micro step标记
    micro_steps = graph.paging_by_micro_step()
    # 开启溢出检测
    if args.overflow_check:
        graph.overflow_check()
    return BuildGraphResult(graph, micro_steps)


def _run_build_graph_compare(input_param, args, nr, br, pbar_info=None):
    logger.info(f'Start building graph for {nr}...')
    graph_n = _build_graph_info(input_param.get('npu_path'), args, pbar_info=pbar_info)
    graph_b = _build_graph_info(input_param.get('bench_path'), args, pbar_info=pbar_info)
    logger.info(f'Building graph for {nr} finished.')
    return BuildGraphTaskInfo(graph_n, graph_b, nr, br, current_time)


def _run_build_graph_single(dump_ranks_path, rank, step, args, pbar_info=None):
    logger.info(f'Start building graph for {rank}...')
    dump_path = os.path.join(dump_ranks_path, rank)
    result = _build_graph_result(dump_path, args, pbar_info=pbar_info)
    if rank != Const.RANK:
        result.rank = get_step_or_rank_int(rank, True)
    logger.info(f'Building graph for step: {step}, rank: {rank} finished.')
    return result


def _run_graph_compare(graph_task_info, input_param, args, pbar_info=None):
    logger.info(f'Start comparing data for {graph_task_info.npu_rank}...')
    graph_n = graph_task_info.graph_info_n
    graph_b = graph_task_info.graph_info_b
    nr = graph_task_info.npu_rank
    graph_comparator = _compare_graph(graph_n, graph_b, input_param, args, pbar_info=pbar_info)
    micro_steps = graph_n.graph.paging_by_micro_step(graph_b.graph)
    # 开启溢出检测
    if args.overflow_check:
        graph_n.graph.overflow_check()
        graph_b.graph.overflow_check()
    graph_result = CompareGraphResult(graph_n.graph, graph_b.graph, graph_comparator, micro_steps)
    if nr != Const.RANK:
        graph_result.rank = get_step_or_rank_int(nr, True)
    logger.info(f'Comparing data for {graph_task_info.npu_rank} finished.')
    return graph_result


def _export_build_graph_result(args, result, pbar_info=None):
    out_path = args.output_path
    graph = result.graph
    micro_steps = result.micro_steps
    overflow_check = args.overflow_check
    logger.info(f'Start exporting graph for {build_output_db_name}...')
    output_db_path = os.path.join(out_path, build_output_db_name)
    config = GraphExportConfig(graph, micro_steps=micro_steps, overflow_check=overflow_check, rank=result.rank,
                               step=result.step, rank_list=args.rank_list if hasattr(args, 'rank_list') else [0],
                               step_list=args.step_list if hasattr(args, 'step_list') else [0])
    try:
        GraphBuilder.to_db(output_db_path, config, pbar_info)
        logger.info(f'Model graph exported successfully, the result file is saved in {output_db_path}')
        return None
    except RuntimeError as e:
        logger.error(f'Failed to export model graph, file: {build_output_db_name}, error: {e}')
        return build_output_db_name


def is_real_data_compare(input_param, npu_ranks, bench_ranks):
    dump_rank_n = input_param.get('npu_path')
    dump_rank_b = input_param.get('bench_path')
    has_real_data = False
    for nr, br in zip(npu_ranks, bench_ranks):
        dump_path_param = {
            'npu_json_path': FileChecker(os.path.join(dump_rank_n, nr, GraphConst.DUMP_FILE), FileCheckConst.FILE,
                                         FileCheckConst.READ_ABLE).common_check(),
            'bench_json_path': FileChecker(os.path.join(dump_rank_b, br, GraphConst.DUMP_FILE), FileCheckConst.FILE,
                                           FileCheckConst.READ_ABLE).common_check()
        }
        has_real_data |= get_dump_mode(dump_path_param) == Const.ALL
    return has_real_data


def _mp_compare(input_param, serializable_args, nr, br, pbar_info=None):
    graph_task_info = _run_build_graph_compare(input_param, serializable_args, nr, br, pbar_info)
    return _run_graph_compare(graph_task_info, input_param, serializable_args, pbar_info)


def _compare_graph_ranks(input_param, args, step=None, pbar_info=None):
    pool = Pool(processes=processes)
    try:
        def err_call(err):
            logger.error(f'Error occurred while comparing graph ranks: {err}')

        serializable_args = SerializableArgs(args)
        # 暂存所有rank的graph，用于匹配rank间的分布式节点
        compare_graph_results = _get_compare_graph_results(input_param, serializable_args, step, (pool, err_call),
                                                           pbar_info)

        serializable_args.rank_list = [result.rank for result in compare_graph_results]

        # 匹配rank间的分布式节点
        if len(compare_graph_results) > 1:
            DistributedAnalyzer({obj.rank: obj.graph_n for obj in compare_graph_results},
                                args.overflow_check).distributed_match()
            DistributedAnalyzer({obj.rank: obj.graph_b for obj in compare_graph_results},
                                args.overflow_check).distributed_match()

        export_res_task_list = []
        create_directory(args.output_path)
        for result in compare_graph_results:
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = f'{Const.RANK}{result.rank}'
                pbar_info_copy = deepcopy(pbar_info)
            export_res_task_list.append(pool.apply_async(_export_compare_graph_result,
                                                         args=(serializable_args, result, pbar_info_copy),
                                                         error_callback=err_call))
        export_res_list = [res.get() for res in export_res_task_list]
        if any(export_res_list):
            failed_names = list(filter(lambda x: x, export_res_list))
            logger.error(f'Unable to export compare graph results: {", ".join(failed_names)}.')
        else:
            logger.info('Successfully exported compare graph results.')
    except Exception as e:
        logger.error(f"Error in _compare_graph_ranks: {e}")
        raise
    finally:
        if pool is not None:
            try:
                pool.close()
                pool.join()
            except Exception as e:
                logger.error(f'Error occurred while closing the pool: {e}')


def _get_compare_graph_results(input_param, serializable_args, step, pool_info, pbar_info=None):
    pool, err_call = pool_info
    dump_rank_n = input_param.get('npu_path')
    dump_rank_b = input_param.get('bench_path')
    npu_ranks = sorted(check_and_return_dir_contents(dump_rank_n, Const.RANK))
    bench_ranks = sorted(check_and_return_dir_contents(dump_rank_b, Const.RANK))
    if npu_ranks != bench_ranks:
        logger.error('The number of ranks in the two runs are different. Unable to match the ranks.')
        raise CompareException(CompareException.INVALID_PATH_ERROR)
    compare_graph_results = []
    if is_real_data_compare(input_param, npu_ranks, bench_ranks):
        mp_task_dict = {}
        for nr, br in zip(npu_ranks, bench_ranks):
            input_param['npu_path'] = os.path.join(dump_rank_n, nr)
            input_param['bench_path'] = os.path.join(dump_rank_b, br)
            build_key = f'{step}_{nr}' if step else f'{nr}'
            input_param_copy = deepcopy(input_param)
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = nr
                pbar_info_copy = deepcopy(pbar_info)
            mp_task_dict[build_key] = pool.apply_async(_run_build_graph_compare,
                                                       args=(input_param_copy, serializable_args, nr, br,
                                                             pbar_info_copy),
                                                       error_callback=err_call)

        mp_res_dict = {k: v.get() for k, v in mp_task_dict.items()}
        for build_key, mp_res in mp_res_dict.items():
            if pbar_info:
                if Const.REPLACEMENT_CHARACTER in build_key:
                    build_key = build_key.split(Const.REPLACEMENT_CHARACTER)[-1]
                pbar_info.task_id = build_key
            compare_graph_results.append(_run_graph_compare(mp_res, input_param, serializable_args, pbar_info))
    else:
        compare_graph_tasks = []
        for nr, br in zip(npu_ranks, bench_ranks):
            input_param['npu_path'] = os.path.join(dump_rank_n, nr)
            input_param['bench_path'] = os.path.join(dump_rank_b, br)
            input_param_copy = deepcopy(input_param)
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = nr
                pbar_info_copy = deepcopy(pbar_info)
            compare_graph_tasks.append(pool.apply_async(_mp_compare,
                                                        args=(input_param_copy, serializable_args, nr, br,
                                                              pbar_info_copy), error_callback=err_call))
        compare_graph_results = [task.get() for task in compare_graph_tasks]
    if step is not None:
        for result in compare_graph_results:
            result.step = get_step_or_rank_int(step)
    return compare_graph_results


def _compare_graph_steps(input_param, args, pbar_info=None):
    dump_step_n = input_param.get('npu_path')
    dump_step_b = input_param.get('bench_path')

    npu_steps = sorted(check_and_return_dir_contents(dump_step_n, Const.STEP))
    bench_steps = sorted(check_and_return_dir_contents(dump_step_b, Const.STEP))

    if npu_steps != bench_steps:
        logger.error('The number of steps in the two runs is different. Unable to match the steps.')
        raise CompareException(CompareException.INVALID_PATH_ERROR)

    args.step_list = sorted([get_step_or_rank_int(step) for step in npu_steps])

    for i, folder_step in enumerate(npu_steps):
        logger.info(f'Start processing data for {folder_step}...')
        input_param['npu_path'] = os.path.join(dump_step_n, folder_step)
        input_param['bench_path'] = os.path.join(dump_step_b, folder_step)

        if pbar_info:
            pbar_info.step = i

        _compare_graph_ranks(input_param, args, step=folder_step, pbar_info=pbar_info) if not args.parallel_merge \
            else _compare_graph_ranks_parallel(input_param, args, step=folder_step)


def _build_graph_ranks(dump_ranks_path, args, step=None, pbar_info=None):
    ranks = sort_rank_number_strings(check_and_return_dir_contents(dump_ranks_path, Const.RANK))
    serializable_args = SerializableArgs(args)
    pool = Pool(processes=processes)
    try:
        def err_call(err):
            logger.error(f'Error occurred while comparing graph ranks: {err}')

        build_graph_tasks = []
        for rank in ranks:
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = rank
                pbar_info_copy = deepcopy(pbar_info)
            build_graph_tasks.append(pool.apply_async(_run_build_graph_single,
                                                      args=(dump_ranks_path, rank, step, serializable_args,
                                                            pbar_info_copy),
                                                      error_callback=err_call))
        build_graph_results = [task.get() for task in build_graph_tasks]

        if step is not None:
            for result in build_graph_results:
                result.step = get_step_or_rank_int(step)

        if args.parallel_params:
            validate_parallel_param(args.parallel_params[0], dump_ranks_path)
            build_graph_results = GraphMerger(build_graph_results, args.parallel_params[0]).merge_graph()

        if len(build_graph_results) > 1 and not args.parallel_merge:
            DistributedAnalyzer({obj.rank: obj.graph for obj in build_graph_results},
                                args.overflow_check).distributed_match()

        create_directory(args.output_path)
        export_build_graph_tasks = []
        serializable_args.rank_list = [result.rank for result in build_graph_results]
        for result in build_graph_results:
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = f'{Const.RANK}{result.rank}'
                pbar_info_copy = deepcopy(pbar_info)
            export_build_graph_tasks.append(pool.apply_async(_export_build_graph_result,
                                                             args=(serializable_args, result, pbar_info_copy),
                                                             error_callback=err_call))
        export_build_graph_result = [task.get() for task in export_build_graph_tasks]
        if any(export_build_graph_result):
            failed_names = list(filter(lambda x: x, export_build_graph_result))
            logger.error(f'Unable to export build graph results: {failed_names}.')
        else:
            logger.info(f'Successfully exported build graph results.')
    except Exception as e:
        logger.error(f"Error in _build_graph_ranks: {e}")
        raise
    finally:
        if pool is not None:
            try:
                pool.close()
                pool.join()
            except Exception as e:
                logger.error(f'Error occurred while closing the pool: {e}')


def _build_graph_steps(dump_steps_path, args, pbar_info=None):
    steps = sorted(check_and_return_dir_contents(dump_steps_path, Const.STEP))
    args.step_list = sorted([get_step_or_rank_int(step) for step in steps])

    for i, step in enumerate(steps):
        logger.info(f'Start processing data for {step}...')
        dump_ranks_path = os.path.join(dump_steps_path, step)
        if pbar_info:
            pbar_info.step = i
        _build_graph_ranks(dump_ranks_path, args, step, pbar_info=pbar_info)


def _compare_and_export_graph(graph_task_info, input_param, args, pbar_info=None):
    result = _run_graph_compare(graph_task_info, input_param, args, pbar_info=pbar_info)
    return _export_compare_graph_result(args, result, pbar_info=pbar_info)


def _compare_graph_ranks_parallel(input_param, args, step=None, pbar_info=None):
    args.fuzzy_match = True
    npu_path = input_param.get('npu_path')
    bench_path = input_param.get('bench_path')
    ranks_n = sort_rank_number_strings(check_and_return_dir_contents(npu_path, Const.RANK))
    ranks_b = sort_rank_number_strings(check_and_return_dir_contents(bench_path, Const.RANK))
    parallel_params = load_parallel_param(input_param)
    if len(parallel_params) != 2:
        raise RuntimeError('Parallel params error in compare graph!')
    validate_parallel_param(parallel_params[0], npu_path)
    validate_parallel_param(parallel_params[1], bench_path, '[Bench]')
    serializable_args = SerializableArgs(args)

    pool = Pool(processes=processes)
    try:
        def err_call(err):
            logger.error(f'Error occurred while comparing graph ranks: {err}')

        # 1.并行构图
        build_graph_tasks_n = []
        build_graph_tasks_b = []
        for rank in ranks_n:
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = rank
                pbar_info_copy = deepcopy(pbar_info)
            build_graph_tasks_n.append(pool.apply_async(_run_build_graph_single,
                                                        args=(npu_path, rank, step, serializable_args, pbar_info_copy),
                                                        error_callback=err_call))
        for rank in ranks_b:
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = rank
                pbar_info_copy = deepcopy(pbar_info)
            build_graph_tasks_b.append(pool.apply_async(_run_build_graph_single,
                                                        args=(
                                                            bench_path, rank, step, serializable_args, pbar_info_copy),
                                                        error_callback=err_call))
        graph_results_n = [task.get() for task in build_graph_tasks_n]
        graph_results_b = [task.get() for task in build_graph_tasks_b]

        # 2.图合并
        build_graph_results_n = GraphMerger(graph_results_n, parallel_params[0]).merge_graph()
        build_graph_results_b = GraphMerger(graph_results_b, parallel_params[1], True).merge_graph()
        if len(build_graph_results_n) != len(build_graph_results_b):
            raise RuntimeError(f'Parallel merge failed because the dp of npu: {len(build_graph_results_n)} '
                               f'is inconsistent with that of bench: {len(build_graph_results_b)}!')
        serializable_args.rank_list = [result.rank for result in build_graph_results_n]
        if pbar_info:
            diff_ranks = list(set(ranks_n) - set([f'{Const.RANK}{result.rank}' for result in build_graph_results_n]))
            for rank in diff_ranks:
                # graph合并到一些rank中，剩余的rank作为task_id不再需要
                if rank in pbar_info.progress_dict:
                    del pbar_info.progress_dict[rank]

        # 3.并行图比对和输出
        export_res_task_list = []
        create_directory(args.output_path)
        for i, result_n in enumerate(build_graph_results_n):
            graph_n = result_n.graph
            graph_b = build_graph_results_b[i].graph
            graph_task_info = BuildGraphTaskInfo(
                _build_graph_info(os.path.join(npu_path, f'rank{graph_n.root.rank}'), args, graph_n),
                _build_graph_info(os.path.join(bench_path, f'rank{graph_b.root.rank}'), args, graph_b),
                f'rank{graph_n.root.rank}', f'rank{graph_b.root.rank}', current_time)
            pbar_info_copy = pbar_info
            if pbar_info:
                pbar_info.task_id = f'{Const.RANK}{result_n.rank}'
                pbar_info_copy = deepcopy(pbar_info)
            export_res_task_list.append(pool.apply_async(_compare_and_export_graph,
                                                         args=(graph_task_info, input_param, serializable_args,
                                                               pbar_info_copy),
                                                         error_callback=err_call))
        export_res_list = [res.get() for res in export_res_task_list]
        if any(export_res_list):
            failed_names = list(filter(lambda x: x, export_res_list))
            logger.error(f'Unable to export compare graph results: {", ".join(failed_names)}.')
        else:
            logger.info('Successfully exported compare graph results.')
    except Exception as e:
        logger.error(f"Error in _compare_graph_ranks_parallel: {e}")
        raise
    finally:
        if pool is not None:
            try:
                pool.close()
                pool.join()
            except Exception as e:
                logger.error(f'Error occurred while closing the pool: {e}')


def _graph_service_parser(parser):
    parser.add_argument("-i", "--input_path", dest="input_path", type=str,
                        help="<Required> The compare input path, a dict json.", required=True)
    parser.add_argument("-o", "--output_path", dest="output_path", type=str,
                        help="<Required> The compare task result out path.", required=True)
    parser.add_argument("-lm", "--layer_mapping", dest="layer_mapping", type=str, nargs='?', const=True,
                        help="<Optional> The layer mapping file path.", required=False)
    parser.add_argument("-oc", "--overflow_check", dest="overflow_check", action="store_true",
                        help="<Optional> whether open overflow_check for graph.", required=False)
    parser.add_argument("-f", "--fuzzy_match", dest="fuzzy_match", action="store_true",
                        help="<Optional> Whether to perform a fuzzy match on the api name.", required=False)


def _parse_args(args):
    input_param = load_json(args.input_path)
    args.input_param = input_param
    npu_path = input_param.get("npu_path")
    bench_path = input_param.get("bench_path")
    args.parallel_merge = check_whether_parallel_merge(input_param)
    args.parallel_params = load_parallel_param(input_param) if args.parallel_merge else None
    check_file_or_directory_path(npu_path, isdir=True)
    args.npu_path = npu_path
    args.bench_path = None
    if bench_path:
        check_file_or_directory_path(bench_path, isdir=True)
        args.bench_path = bench_path
    return args


def _graph_service_command(args):
    npu_path = args.npu_path
    bench_path = args.bench_path
    input_param = args.input_param
    if check_file_type(npu_path) == FileCheckConst.DIR and not bench_path:
        content = check_directory_content(npu_path)
        if content == GraphConst.RANKS:
            _build_graph_ranks_with_pbar(npu_path, args)
        elif content == GraphConst.STEPS:
            _build_graph_steps_with_pbar(npu_path, args)
        else:
            _build_graph_with_pbar(npu_path, args)
    elif check_file_type(npu_path) == FileCheckConst.DIR and check_file_type(bench_path) == FileCheckConst.DIR:
        content_n = check_directory_content(npu_path)
        content_b = check_directory_content(bench_path)
        if content_n != content_b:
            raise ValueError('The directory structures of npu_path and bench_path are inconsistent.')
        if content_n == GraphConst.RANKS:
            _compare_graph_ranks_with_pbar(input_param, args)
        elif content_n == GraphConst.STEPS:
            _compare_graph_steps_with_pbar(input_param, args)
        else:
            _compare_graph_with_pbar(input_param, args)
    else:
        logger.error("The npu_path or bench_path should be a folder.")
        raise CompareException(CompareException.INVALID_COMPARE_MODE)


@dataclass
class ProgressConfig:
    core_func: Callable
    get_ranks: Callable
    db_name: str
    pbar_info_kwargs: dict = None
    use_monitor_thread: bool = True
    tqdm_total: Optional[int] = None


def _run_with_progress(param, args, config: ProgressConfig):
    """通用进度条处理"""

    monitor_thread = None
    pbar_info = None
    ranks = None

    try:
        if config.use_monitor_thread:
            manager = Manager()
            progress_dict = manager.dict()
            pbar_info = PbarInfo(progress_dict=progress_dict, **config.pbar_info_kwargs)
            ranks = config.get_ranks(param)
        else:
            pbar_info = PbarInfo(**config.pbar_info_kwargs)

        tqdm_args = {
            "desc": GraphConst.PBAR_DESC_PREFIX,
            "total": config.tqdm_total if config.tqdm_total is not None else pbar_info.total,
            "bar_format": GraphConst.BAR_FORMAT
        }

        with tqdm(**tqdm_args) as pbar:
            # 单进程场景直接更新pbar，多进程场景需要通过monitor thread从共享dict中获取进度更新pbar
            if config.use_monitor_thread:
                monitor_thread = threading.Thread(target=monitor_progress, args=(pbar_info, pbar, ranks))
                monitor_thread.start()
            else:
                pbar_info.pbar = pbar

            config.core_func(param, args, pbar_info=pbar_info)

            post_process_db(os.path.join(args.output_path, config.db_name), pbar_info=pbar_info)

            if config.use_monitor_thread and monitor_thread:
                monitor_thread.join(timeout=5)

    except KeyboardInterrupt:
        logger.warning("Interrupted by user, terminating processes and cleaning up...")
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
    finally:
        ProcessInfo.process_running = False
        if config.use_monitor_thread and pbar_info:
            pbar_info.stop_monitor = True


def _build_graph_ranks_with_pbar(npu_path, args):
    def get_ranks(param):
        return check_and_return_dir_contents(param, Const.RANK)

    _run_with_progress(
        param=npu_path,
        args=args,
        config=ProgressConfig(
            core_func=_build_graph_ranks,
            get_ranks=get_ranks,
            pbar_info_kwargs={},
            db_name=build_output_db_name,
        )
    )


def _build_graph_steps_with_pbar(npu_path, args):
    steps = check_and_return_dir_contents(npu_path, Const.STEP)

    def get_ranks(param):
        return check_and_return_dir_contents(os.path.join(param, steps[0]), Const.RANK)

    _run_with_progress(
        param=npu_path,
        args=args,
        config=ProgressConfig(
            core_func=_build_graph_steps,
            get_ranks=get_ranks,
            pbar_info_kwargs={"step_total": len(steps)},
            db_name=build_output_db_name,
        )
    )


def _build_graph_with_pbar(npu_path, args):
    def core_func(param, args, pbar_info):
        result = _build_graph_result(param, args, pbar_info)
        create_directory(args.output_path)
        file_name = _export_build_graph_result(args, result, pbar_info)
        if file_name:
            logger.error('Failed to export model build graph.')

    _run_with_progress(
        param=npu_path,
        args=args,
        config=ProgressConfig(
            core_func=core_func,
            get_ranks=lambda x: None,
            pbar_info_kwargs={},
            db_name=build_output_db_name,
            use_monitor_thread=False,
            tqdm_total=GraphConst.PBAR_TOTAL
        )
    )


def _compare_graph_ranks_with_pbar(input_param, args):
    def core_func(param, args, pbar_info):
        if args.parallel_merge:
            _compare_graph_ranks_parallel(param, args, pbar_info=pbar_info)
        else:
            _compare_graph_ranks(param, args, pbar_info=pbar_info)

    def get_ranks(param):
        return check_and_return_dir_contents(param.get("npu_path"), Const.RANK)

    _run_with_progress(
        param=input_param,
        args=args,
        config=ProgressConfig(
            core_func=core_func,
            get_ranks=get_ranks,
            pbar_info_kwargs={"stage_total": 5},
            db_name=compare_output_db_name
        )
    )


def _compare_graph_steps_with_pbar(input_param, args):
    steps = check_and_return_dir_contents(input_param.get("npu_path"), Const.STEP)

    def get_ranks(param):
        return check_and_return_dir_contents(os.path.join(param.get("npu_path"), steps[0]), Const.RANK)

    _run_with_progress(
        param=input_param,
        args=args,
        config=ProgressConfig(
            core_func=_compare_graph_steps,
            get_ranks=get_ranks,
            pbar_info_kwargs={"stage_total": 5, "step_total": len(steps)},
            db_name=compare_output_db_name
        )
    )


def _compare_graph_with_pbar(input_param, args):
    def core_func(param, args, pbar_info):
        result = _compare_graph_result(param, args, pbar_info=pbar_info)
        create_directory(args.output_path)
        file_name = _export_compare_graph_result(args, result, pbar_info=pbar_info)
        if file_name:
            logger.error('Failed to export model compare graph.')

    _run_with_progress(
        param=input_param,
        args=args,
        config=ProgressConfig(
            core_func=core_func,
            get_ranks=lambda x: None,
            pbar_info_kwargs={"pbar": None, "stage_total": 5},
            db_name=compare_output_db_name,
            use_monitor_thread=False,
            tqdm_total=GraphConst.PBAR_TOTAL
        )
    )


def _pt_graph_service_parser(parser):
    _graph_service_parser(parser)


def _pt_graph_service_command(args):
    args = _parse_args(args)
    _graph_service_command(args)


def _ms_graph_service_parser(parser):
    _graph_service_parser(parser)


def _ms_graph_service_command(args):
    args = _parse_args(args)
    _graph_service_command(args)


class CompareGraphResult:
    def __init__(self, graph_n, graph_b, graph_comparator, micro_steps, rank=0, step=0):
        self.graph_n = graph_n
        self.graph_b = graph_b
        self.graph_comparator = graph_comparator
        self.micro_steps = micro_steps
        self.rank = rank
        self.step = step


class BuildGraphResult:
    def __init__(self, graph, micro_steps=0, rank=0, step=0):
        self.graph = graph
        self.micro_steps = micro_steps
        self.rank = rank
        self.step = step


class PbarInfo:
    def __init__(self, pbar=None, progress_dict=None, task_id='', step=0, step_total=1, stage_total=2):
        self.pbar = pbar
        self.progress_dict = progress_dict
        self.task_id = task_id
        self.step = step
        self.step_total = step_total
        self.total = GraphConst.PBAR_TOTAL * step_total
        self.stage_total = stage_total * step_total  # 有几个阶段
        self.current_stage_dict = Manager().dict()  # 当前阶段，进程共享
        self.stage_progress = self.total // self.stage_total  # 每个阶段的最大进度
        self.stop_monitor = False

    def __deepcopy__(self, memo):
        new_obj = PbarInfo()
        new_obj.progress_dict = self.progress_dict
        new_obj.task_id = self.task_id
        new_obj.step = self.step
        new_obj.step_total = self.step_total
        new_obj.stage_total = self.stage_total
        new_obj.current_stage_dict = self.current_stage_dict
        new_obj.stage_progress = self.stage_progress
        new_obj.total = self.total
        new_obj.stop_monitor = self.stop_monitor
        return new_obj
