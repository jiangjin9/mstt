import os
from collections import defaultdict
from dataclasses import dataclass
import re
from typing import Optional, List

from msprof_analyze.cluster_analyse.cluster_data_preprocess.data_preprocessor import DataPreprocessor
from msprof_analyze.cluster_analyse.cluster_data_preprocess.mindspore_data_preprocessor import MindsporeDataPreprocessor
from msprof_analyze.cluster_analyse.cluster_data_preprocess.pytorch_data_preprocessor import PytorchDataPreprocessor
from msprof_analyze.cluster_analyse.cluster_data_preprocess.msprof_data_preprocessor import MsprofDataPreprocessor
from msprof_analyze.prof_common.path_manager import PathManager
from msprof_analyze.prof_common.constant import Constant
from msprof_analyze.prof_common.logger import get_logger

logger = get_logger()


class ProfDataAllocate:

    DB_PATTERNS = {
        Constant.PYTORCH: re.compile(r'^ascend_pytorch_profiler(?:_\d+)?\.db$'),
        Constant.MINDSPORE: re.compile(r'^ascend_mindspore_profiler(?:_\d+)?\.db$'),
        Constant.MSPROF: re.compile(r'^msprof_\d{14}\.db$'),
        Constant.MSMONITOR: re.compile(r'^msmonitor_\d{7}_\d{14}_(\d+)\.db$')  # todo: 名字格式确定
    }

    ASCEND_PT = "ascend_pt"
    ASCEND_MS = "ascend_ms"
    PROF = "PROF_"

    def __init__(self, profiling_path):
        self.profiling_path = profiling_path
        self.data_type = ""
        self.data_map = {}
        self.prof_type = ""

    @staticmethod
    def match_file_pattern_in_dir(dir_name, file_pattern):
        for file_name in os.listdir(dir_name):
            if file_pattern.match(file_name):
                return file_name
        return ""

    def allocate_prof_data(self):
        if self.allocate_db_prof_data() and self.prof_type != Constant.MSMONITOR:  # msmonitor优先级最低，还需要继续判断
            return len(self.data_map)
        if not self.allocate_text_prof_data() or len(self.data_map) == 0:
            logger.error(f"Failed to allocate profiling data!")
            return False
        return True

    def allocate_db_prof_data(self):
        pytorch_data_map = defaultdict(list)
        mindspore_data_map = defaultdict(list)
        msmonitor_data_map = defaultdict(list)
        for root, dirs, files in PathManager.limited_depth_walk(self.profiling_path):
            for dir_name in dirs:
                # 对于 pytorch/mindspore 数据，在 ASCNED_PROFILER_OUTPUT 目录下搜索 DB
                if dir_name == Constant.ASCEND_PROFILER_OUTPUT:
                    for prof_type in [Constant.PYTORCH, Constant.MINDSPORE]:
                        pattern = self.DB_PATTERNS.get(prof_type)
                        file_name = self.match_file_pattern_in_dir(dir_name, pattern)
                        if not file_name:
                            continue
                        rank_id = self._extract_rank_id_from_pattern_match(pattern, file_name)
                        if rank_id == -1:
                            continue
                        if prof_type == Constant.PYTORCH:
                            pytorch_data_map[rank_id].append(root)
                        else:
                            mindspore_data_map[rank_id].append(root)
            # 在文件中正则匹配msmonitor_xxx_x.db
            msmonitor_pattern = self.DB_PATTERNS.get(Constant.MSMONITOR)
            for file in files:
                if file.endswith(".db") and msmonitor_pattern.match(file):
                    rank_id = self._extract_rank_id_from_pattern_match(msmonitor_pattern, file)
                    msmonitor_data_map[rank_id].append(os.path.join(root, file))

        if pytorch_data_map or mindspore_data_map or msmonitor_data_map:
            self.data_type = Constant.DB
        else:
            return False

        # 检查是否多种类型文件同时存在
        if pytorch_data_map and mindspore_data_map:
            logger.error(f"Can not analysis pytorch and mindspore at the same time!")
            self.prof_type = Constant.INVALID
            return False
        # 确定采集类型prof_type
        if pytorch_data_map:
            if msmonitor_data_map:
                logger.warning(f"Find pytorch and msmonitor data at the same time! Just analysis pytorch data!")
            self.prof_type = Constant.PYTORCH
            self.data_map = DataPreprocessor.postprocess_data_map(pytorch_data_map, self.prof_type)
        if mindspore_data_map:
            if msmonitor_data_map:
                logger.warning(f"Find mindspore and msmonitor data at the same time! Just analysis mindspore data!")
            self.prof_type = Constant.MINDSPORE
            self.data_map = DataPreprocessor.postprocess_data_map(mindspore_data_map, self.prof_type)
        if msmonitor_data_map:
            self.prof_type = Constant.MSMONITOR
            self.data_map = DataPreprocessor.postprocess_data_map(msmonitor_data_map, self.prof_type)

        return True

    def allocate_text_prof_data(self):
        if self.prof_type == Constant.INVALID:
            return False

        ascend_pt_dirs = []
        ascend_ms_dirs = []
        prof_dirs = []
        for root, dirs, _ in PathManager.limited_depth_walk(self.profiling_path):
            for dir_name in dirs:
                if dir_name.endswith(self.ASCEND_PT):
                    ascend_pt_dirs.append(os.path.join(root, dir_name))
                if dir_name.endswith(self.ASCEND_MS):
                    ascend_ms_dirs.append(os.path.join(root, dir_name))
                if dir_name.startswith(self.PROF):
                    prof_dirs.append(os.path.join(root, dir_name))
        pytorch_processor = PytorchDataPreprocessor(ascend_pt_dirs)
        pt_data_map = pytorch_processor.get_data_map()
        ms_processor = MindsporeDataPreprocessor(ascend_ms_dirs)
        ms_data_map = ms_processor.get_data_map()

        if pt_data_map and ms_data_map:
            logger.error("Can not analyze pytorch and mindspore meantime.")
            self.prof_type = Constant.INVALID
            return False
        self.data_type = Constant.TEXT
        if pt_data_map:
            self.prof_type = Constant.PYTORCH
            self.data_map = pt_data_map
            return True
        if ms_data_map:
            self.prof_type = Constant.MINDSPORE
            self.data_map = ms_data_map
            return True
        # 统一处理msprof数据
        msprof_processor = MsprofDataPreprocessor(prof_dirs)
        self.prof_type = Constant.MSPROF
        self.data_map = msprof_processor.get_data_map()
        self.data_type = msprof_processor.get_data_type()
        return True

    def _extract_rank_id_from_pattern_match(self, match: re.Match, prof_type: str):
        """从匹配结果中提取rank_id"""
        try:
            if prof_type == Constant.MSMONITOR:
                return int(match.group(2))  # msmonitor_{pid}_{rankid}
            elif prof_type in [Constant.PYTORCH, Constant.MINDSPORE]:
                return int(match.group(1))
            else:
                logger.error(f"Unsupported prof_type {prof_type}. Can not extract rank_id from profile db.")
                return -1
        except (IndexError, ValueError):
            return -1

