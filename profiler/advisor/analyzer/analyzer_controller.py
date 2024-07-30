import copy
import logging
import json
import sys
import os
from pathlib import Path

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "compare_tools"))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "cluster_analyse"))

from profiler.advisor.analyzer.cluster.slow_rank_analyzer import SlowRankAnalyzer
from profiler.advisor.analyzer.cluster.slow_link_analyzer import SlowLinkAnalyzer
from profiler.advisor.analyzer.computation.pp_stage_computation_analyzer import PPStageComputationAnalyzer
from profiler.advisor.common import constant as const
from profiler.advisor.utils.obs_utils import ObsProfilingFileHandler, enable_mox, MoxUtils
from profiler.advisor.interface.interface import Interface
from profiler.cluster_analyse.cluster_data_preprocess.pytorch_data_preprocessor import PytorchDataPreprocessor
from profiler.advisor.common.analyzer_scopes import SupportedScopes

logger = logging.getLogger()


class AnalyzerController:
    OBS_PREFIX = "obs://"
    CLUSTER_RANK_THRESHOLD = 2

    def __init__(self, dimensions, **kwargs):
        self.dimensions = dimensions
        self.kwargs = kwargs
        self.slow_rank_analyzer = None
        self.slow_link_analyzer = None
        self.cluster_local_data_map = {}
        self.default_rank_id = None
        self.rank_id_map = {}
        self._is_cluster = False

    def do_analysis(self):
        result_list = []

        profiling_path = self.kwargs.get("profiling_path")
        benchmark_profiling_path = self.kwargs.get("benchmark_profiling_path")

        if not self._check_profiling_path_valid(profiling_path):
            logger.error("Got invalid argument '-d/--profiling_path' %s, skip analysis", profiling_path)
            return
        if benchmark_profiling_path and not self._check_profiling_path_valid(benchmark_profiling_path):
            logger.error("Got invalid argument '-bp/--benchmark_profiling_path' %s, skip analysis",
                         benchmark_profiling_path)
            return

        self._is_cluster = self._is_cluster_profiling(profiling_path)
        if not self._is_cluster:
            job_list = self.single_rank_analysis(profiling_path, benchmark_profiling_path)
        else:
            job_list = self.cluster_analysis(profiling_path, benchmark_profiling_path)

        for i, (dimension, scope, interface, kwargs) in enumerate(job_list[::-1]):
            result_list.append(
                interface.get_result(dimension, scope, render_html=i == len(job_list) - 1, output_dict=False, **kwargs)
            )

        for result in result_list[::-1]:
            if result and hasattr(result, "show"):
                result.show()
                break

    def single_rank_analysis(self, profiling_path, benchmark_profiling_path=None):
        job_list = []

        profiling_path = self._get_profiling_path_by_rank(profiling_path)
        benchmark_profiling_path = self._get_profiling_path_by_rank(benchmark_profiling_path)

        # 单卡场景无通信和集群分析
        for dim in [Interface.COMMUNICATION, Interface.CLUSTER]:
            if dim in self.dimensions:
                self.dimensions.remove(dim)

        for dimension in self.dimensions:
            dimension_analysis_func_name = f"{dimension}_analysis"
            if not hasattr(self, dimension_analysis_func_name):
                continue
            logger.info("Start %s analysis", dimension)
            job_list += getattr(self, dimension_analysis_func_name)(profiling_path)

        if benchmark_profiling_path:
            # kernel/api 比对
            job_list += self._single_profiling_comparison(profiling_path, benchmark_profiling_path)
        else:
            # 单卡性能拆解
            self.overall(profiling_path)
        return job_list

    def cluster_analysis(self, profiling_path, benchmark_profiling_path=None):
        job_list = []

        # 单集群profiling分析：下发、通信、计算、显存/内存
        for dimension in self.dimensions:
            dimension_analysis_func_name = f"cluster_{dimension}_analysis"
            if not hasattr(self, dimension_analysis_func_name):
                continue
            logger.info("Start cluster %s analysis", dimension)
            job_list += getattr(self, dimension_analysis_func_name)(profiling_path)

        if benchmark_profiling_path:
            # 两个集群profiling比对分析
            job_list += self._cluster_profiling_comparison(profiling_path, benchmark_profiling_path)
        else:
            # TODO 集群计算/下发/通信 cluster analysis topk
            self.overall(profiling_path)
        return job_list

    def overall(self, profiling_path):
        if self._is_cluster:
            self.slow_rank_analyzer.optimize(template_key=Interface.OVERALL)
            self.slow_link_analyzer.optimize(template_key=Interface.OVERALL)
        else:
            from profiler.advisor.analyzer.overall.overall_summary_analyzer import OverallSummaryAnalyzer
            overall_analyzer = OverallSummaryAnalyzer(profiling_path)
            overall_analyzer.optimize()

    def schedule_analysis(self, profiling_path, benchmark_profiling_path=None, step=None, benchmark_step=None):
        # 任意单卡的下发分析

        kwargs = copy.deepcopy(self.kwargs)
        job_list = []

        kwargs["profiling_path"] = profiling_path
        kwargs["benchmark_profiling_path"] = benchmark_profiling_path
        kwargs["step"] = step
        kwargs["benchmark_step"] = benchmark_step

        for dimension in [Interface.SCHEDULE, Interface.DATALOADER]:
            for scope in Interface.get_scope(dimension):
                interface = Interface(**kwargs)
                job_list.append((dimension, scope, interface, kwargs))
        return job_list

    def computation_analysis(self, profiling_path, benchmark_profiling_path=None, step=None,
                             benchmark_step=None, stage=None):
        # 任意单卡的计算分析

        kwargs = copy.deepcopy(self.kwargs)
        kwargs["profiling_path"] = profiling_path
        kwargs["benchmark_profiling_path"] = benchmark_profiling_path
        kwargs["step"] = step
        kwargs["benchmark_step"] = benchmark_step
        kwargs["stage"] = stage
        job_list = []

        for dimension in [Interface.COMPUTATION]:
            for scope in Interface.get_scope(dimension):
                if scope == SupportedScopes.STAGE_COMPUTE:
                    continue
                interface = Interface(**kwargs)
                job_list.append((dimension, scope, interface, kwargs))
        return job_list

    def communication_analysis(self, profiling_path, benchmark_profiling_path=None, step=None, benchmark_step=None):
        # 任意单卡的通信分析

        job_list = []
        # TODO，根据当前的讨论，这块主要是基于带宽的分析，需要能闭环通信重传、算子带宽异常检测 等问题
        return job_list

    def memory_analysis(self, profiling_path, benchmark_profiling_path=None, step=None, benchmark_step=None):
        # 任意单卡的内存分析

        kwargs = copy.deepcopy(self.kwargs)
        job_list = []

        kwargs["profiling_path"] = profiling_path
        kwargs["benchmark_profiling_path"] = benchmark_profiling_path
        kwargs["step"] = step
        kwargs["benchmark_step"] = benchmark_step

        for dimension in [Interface.MEMORY]:
            for scope in Interface.get_scope(dimension):
                interface = Interface(**kwargs)
                job_list.append((dimension, scope, interface, kwargs))
        return job_list

    def cluster_schedule_analysis(self, profiling_path):
        # 目标集群profiling数据下发分析，不包含两个集群profiling数据的比对分析

        job_list = []
        global_step_rank = self.slow_rank_analyzer.get_global_step_rank(SlowRankAnalyzer.FREE)
        slow_rank_id = global_step_rank.get("maximum", {}).get("rank_id") or self.default_rank_id
        slow_step = global_step_rank.get("maximum", {}).get("step")
        analysis_profiling_path = self._get_profiling_path_by_rank(profiling_path, slow_rank_id)

        logger.info("Rank %s and step %s with max free", slow_rank_id, slow_step)

        job_list += self.schedule_analysis(analysis_profiling_path, step=slow_step)
        return job_list

    def cluster_communication_analysis(self, profiling_path):
        # 目标集群profiling数据通信分析，不包含两个集群profiling数据的比对分析

        job_list = []

        for bindwidth_type in [SlowLinkAnalyzer.SDMA, SlowLinkAnalyzer.RDMA]:
            global_step_rank = self.slow_link_analyzer.get_global_step_rank(bindwidth_type)
            # 获取带宽最小的卡进行分析
            target_rank_id = global_step_rank.get("minimum", {}).get("rank_id") or self.default_rank_id
            step = global_step_rank.get("minimum", {}).get("step")
            analysis_profiling_path = self._get_profiling_path_by_rank(profiling_path, target_rank_id)
            logger.info("Rank %s and step %s with minimum %s bindwidth", target_rank_id, step, bindwidth_type)
            job_list += self.communication_analysis(analysis_profiling_path, step=step)

        return job_list

    def cluster_computation_analysis(self, profiling_path):
        # 目标集群profiling数据计算分析，不包含两个集群profiling数据的比对分析；如果有pp stage，则对不同stage进行计算分析

        job_list = []
        global_step_rank = self.slow_rank_analyzer.get_global_step_rank(SlowRankAnalyzer.COMPUTE)
        stage_step_rank = self.slow_rank_analyzer.get_stage_step_rank(SlowRankAnalyzer.COMPUTE)

        if stage_step_rank:
            # 对不同pp stage取min max进行分析
            logger.info("Analysis steps and ranks of different pipeline parallel stages are %s",
                        json.dumps(stage_step_rank))

            stages_profiling_path = []
            for stage, step_rank_info in stage_step_rank.items():
                rank_id = step_rank_info.get("maximum", {}).get("rank_id")
                step = step_rank_info.get("maximum", {}).get("step")
                logger.info("For %s, slow rank id is %s, step is %s", stage, rank_id, step)
                stages_profiling_path.append(
                    dict(
                        stage=stage,
                        rank_id=rank_id,
                        step=step,
                        profiling_path=self._get_profiling_path_by_rank(profiling_path, rank_id)
                    )
                )
            kwargs = {"stages_profiling_path": stages_profiling_path, "profiling_path": profiling_path}
            job_list.append((Interface.COMPUTATION, SupportedScopes.STAGE_COMPUTE, Interface(**kwargs), kwargs))
            # pp_stage_computation_analyzer = PPStageComputationAnalyzer()
            # pp_stage_computation_analyzer.optimize(stages_profiling_path)

        else:
            # 不区分stage，对所有卡取Min max进行分析
            logger.info("Without pipeline parallel stage, Global analysis steps and ranks is %s",
                        json.dumps(global_step_rank))
            slow_rank_id = global_step_rank.get("maximum", {}).get("rank_id") or self.default_rank_id
            slow_step = global_step_rank.get("maximum", {}).get("step")
            # 如果没有标杆profiling数据的rank id，说明没有快慢卡问题，直接对默认rank id进行分析，因此这里取值为None
            fast_rank_id = global_step_rank.get("minimum", {}).get("rank_id")
            fast_step = global_step_rank.get("minimum", {}).get("step")

            logger.info("Max compute for rank %s with step %s, min compute for rank %s with step %s", slow_rank_id,
                        slow_step, fast_rank_id, fast_step)

            job_list += self.computation_analysis(
                self._get_profiling_path_by_rank(profiling_path, slow_rank_id),
                self._get_profiling_path_by_rank(profiling_path, fast_rank_id),
                slow_step,
                fast_step
            )

        return job_list

    def cluster_memory_analysis(self, profiling_path):
        # 目标集群profiling数据内存分析，当前memory识别的两个算子，导致的问题都是大的free，因此选择FREE最慢的卡进行分析

        job_list = []
        global_step_rank = self.slow_rank_analyzer.get_global_step_rank(SlowRankAnalyzer.FREE)
        slow_rank_id = global_step_rank.get("maximum", {}).get("rank_id") or self.default_rank_id
        slow_step = global_step_rank.get("maximum", {}).get("step")
        analysis_profiling_path = self._get_profiling_path_by_rank(profiling_path, slow_rank_id)

        logger.info("Rank %s and step %s with max free", slow_rank_id, slow_step)

        job_list += self.memory_analysis(analysis_profiling_path, step=slow_step)
        return job_list

    def _single_profiling_comparison(self, profiling_path, benchmark_profiling_path, step=None,
                                     benchmark_step=None):
        # TODO 基于compare tools 对比计算下发
        return []

    def _cluster_profiling_comparison(self, profiling_path, benchmark_profiling_path):
        # 从计算、下发和通信三个维度对集群profiling数据进行对比

        job_list = []
        benchmark_profiling_path = self._get_profiling_path_by_rank(benchmark_profiling_path)
        benchmark_slow_rank_analyzer = SlowRankAnalyzer(benchmark_profiling_path)
        benchmark_slow_link_analyzer = SlowLinkAnalyzer(benchmark_profiling_path)

        # 计算和下发分析
        headers = self.slow_rank_analyzer.format_datas.get("headers", [])
        target_cluster_statistic_data = self.slow_rank_analyzer.format_datas.get("data", [])
        benchmark_cluster_statistic_data = benchmark_slow_rank_analyzer.format_datas.get("data", [])
        job_list += self._cluster_data_comparison(profiling_path,
                                                  benchmark_profiling_path,
                                                  target_cluster_statistic_data,
                                                  benchmark_cluster_statistic_data,
                                                  headers,
                                                  [SlowRankAnalyzer.COMPUTE, SlowRankAnalyzer.FREE],
                                                  get_max=True)

        # 通信分析
        headers = self.slow_link_analyzer.format_datas.get("headers", [])
        target_communication_data = self.slow_link_analyzer.format_datas.get("data", [])
        benchmark_communication_data = benchmark_slow_link_analyzer.format_datas.get("data", [])
        job_list += self._cluster_data_comparison(profiling_path,
                                                  benchmark_profiling_path,
                                                  target_communication_data,
                                                  benchmark_communication_data,
                                                  headers,
                                                  [SlowLinkAnalyzer.SDMA, SlowLinkAnalyzer.RDMA],
                                                  get_max=False)
        return job_list

    def _cluster_data_comparison(self, profiling_path, benchmark_profiling_path, target_data, benchmark_data, headers,
                                 comparison_dims, get_max=False):
        # #low rank/slow link结果逐行对比获取差值最大的rank和step进行单卡分析
        job_list = []
        if len(target_data) != len(benchmark_data):
            logger.warning(
                "Number of rank ids of Benchmark profiling not equals to target profiling, skip cluster comparison.")
            return job_list

        for dimension in comparison_dims:
            step_for_comparison, rank_id_for_comparison = AnalyzerController._get_step_rank_for_cluster_statistic_diff(
                target_data,
                benchmark_data,
                headers,
                dimension,
                get_max=get_max
            )
            rank_profiling_path = self._get_profiling_path_by_rank(profiling_path, rank_id_for_comparison)
            rank_benchmark_profiling_path = self._get_profiling_path_by_rank(
                benchmark_profiling_path,
                rank_id_for_comparison
            )

            job_list += self._single_profiling_comparison(
                rank_profiling_path,
                rank_benchmark_profiling_path,
                step_for_comparison,
                step_for_comparison
            )
        return job_list

    def _is_cluster_profiling(self, profiling_path):
        # 判断是否为集群场景，obs场景没办法调用PytorchDataPreprocessor判断是否是集群场景，只能根据ascend_pt后缀来判断

        if not profiling_path.startswith(self.OBS_PREFIX):
            # 数据在本地盘
            path_list = [os.path.join(profiling_path, dir_name) for dir_name in os.listdir(profiling_path)]
            ascend_pt_dirs = [path for path in path_list if os.path.isdir(path) and path.endswith("ascend_pt")]
            data_processor = PytorchDataPreprocessor(ascend_pt_dirs)

            self.cluster_local_data_map[profiling_path] = data_processor.get_data_map()

            if not self.cluster_local_data_map or not self.cluster_local_data_map.get(profiling_path):
                return False

            self.default_rank_id = list(self.cluster_local_data_map[profiling_path].keys())[0]

            self.slow_rank_analyzer = SlowRankAnalyzer(profiling_path)
            self.slow_link_analyzer = SlowLinkAnalyzer(profiling_path)
            # 仅八卡及以上认为是集群场景
            return len(self.cluster_local_data_map[profiling_path]) >= self.CLUSTER_RANK_THRESHOLD

        # 数据在obs上
        logger.info(f"Obs profiling path: %s", profiling_path)
        path_list = [file_name.endswith("ascend_pt") for file_name in
                     MoxUtils.list_directory(profiling_path)]
        obs_profiling_handler = ObsProfilingFileHandler(collection_path=profiling_path)
        if sum(path_list) >= self.CLUSTER_RANK_THRESHOLD:
            obs_profiling_handler.download_files_by_pattern(const.CLUSTER_ANALYSIS_FILE_PATTERN)
            local_profiling_path = obs_profiling_handler.get_cluster_analysis_local_path()
            self.slow_rank_analyzer = SlowRankAnalyzer(local_profiling_path)
            self.slow_link_analyzer = SlowLinkAnalyzer(local_profiling_path)
            return True
        else:
            return False

    def _get_profiling_path_by_rank(self, profiling_path, rank_id=None):
        # 根据传入的集群/单卡 profiling数据路径，以及rank id，获取对应rank的profiling数据路径，如果数据在obs则会自动下载至本地。

        if not profiling_path:
            return None

        if profiling_path.startswith(self.OBS_PREFIX):
            # profiling数据在obs上时，自动下载对应rank的数据至本地，并返回本地路径
            return self._get_target_profiling_path_for_obs(profiling_path, rank_id)

        return self._get_target_profiling_path_for_local(profiling_path, rank_id)

    def _get_target_profiling_path_for_local(self, profiling_path, rank_id):
        rank_id_map = self.cluster_local_data_map.get(profiling_path, {})
        if rank_id is None or not rank_id_map:
            return profiling_path

        return rank_id_map.get(rank_id)

    def _get_target_profiling_path_for_obs(self, profiling_path, rank_id):
        # 自动下载obs上对应数据至本地，并返回本地路径

        if not MoxUtils.check_dir_exist(profiling_path):
            return None
        obs_profiling_handler = ObsProfilingFileHandler(collection_path=profiling_path)

        if not obs_profiling_handler.rank_ids:
            logger.error("Can not find file like '%s' from profiling path %s", const.PROFILER_INFO_FILE_PATTERN,
                         profiling_path)

        if rank_id and rank_id not in obs_profiling_handler.rank_ids:
            logger.warning("File 'profiler_info_%s.json' not exists in profiling path %s", rank_id, profiling_path)
            return None

        if not rank_id and obs_profiling_handler.rank_ids:
            rank_id = obs_profiling_handler.rank_ids[0]

        obs_profiling_handler.download_rank_profiling_files([rank_id])
        target_profiling_path = obs_profiling_handler.get_rank_profiling_local_path(rank_id)
        return target_profiling_path

    def _check_profiling_path_valid(self, profiling_path):
        # 检查profiling数据路径是否存在，支持obs路径和本地路径

        if profiling_path.startswith(self.OBS_PREFIX):
            if not enable_mox:
                logger.error("Only support analyze obs profiling while in ModelArts")
                return False

            if not MoxUtils.check_dir_exist(profiling_path):
                logger.error("Obs profiling path is not existed. Invalid profiling path: %s", profiling_path)
                return False
            return True
        elif not Path(profiling_path).exists():
            logger.error("Profiling path is not existed. Invalid profiling path: %s", profiling_path)
            return False
        else:
            return True

    @staticmethod
    def _get_step_rank_for_cluster_statistic_diff(target_cluster_statistic_data, benchmark_cluster_statistic_data,
                                                  headers, dimension, get_max=False):
        if dimension not in headers:
            logger.error("Error dimension %s for cluster statistics data, optionals are %s.", dimension, headers)
            return None, None

        dimension_index = headers.index(dimension)
        diff_record = []
        for target_row_data, benchmark_row_data in zip(target_cluster_statistic_data, benchmark_cluster_statistic_data):
            target_data = target_row_data[dimension_index]
            benchmark_data = benchmark_row_data[dimension_index]
            if not isinstance(target_data, (int, float)) or not isinstance(benchmark_data, (int, float)):
                continue
            diff_record.append(target_data - benchmark_data)

        if SlowRankAnalyzer.compute_max_gap_ratio(diff_record, sum(diff_record) / len(
                diff_record)) < SlowRankAnalyzer.RATIO_THRESHOLD:
            return None, None

        value = max(diff_record) if get_max else min(diff_record)
        value_index = diff_record.index(value)
        step = target_cluster_statistic_data[value_index][headers.index("step")]
        target_rank_id = target_cluster_statistic_data[value_index][headers.index("rank_id")]

        return step, target_rank_id
