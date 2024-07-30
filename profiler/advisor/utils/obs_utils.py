import os
import re
import shutil
import logging

from profiler.advisor.common import constant as const
from profiler.advisor.utils.utils import ParallelJob, singleton

try:
    import moxing as mox

    enable_mox = True
except ModuleNotFoundError:
    enable_mox = False

logger = logging.getLogger()


class MoxUtils:
    @staticmethod
    def data_copy(src_dir, dst_dir, is_dir=False):
        if is_dir:
            mox.file.copy_parallel(src_dir, dst_dir)
        else:
            mox.file.copy(src_dir, dst_dir)

    @staticmethod
    def check_file_exist(file_path):
        return mox.file.exists(file_path)

    @staticmethod
    def check_dir_exist(dir_path):
        return mox.file.is_directory(dir_path)

    @staticmethod
    def list_directory(dir_path, recursive=False):
        return mox.file.list_directory(dir_path, recursive)


@singleton
class ObsProfilingFileHandler:

    def __init__(self, collection_path):

        self.collection_path = collection_path.rstrip("/")
        self.files = MoxUtils.list_directory(collection_path, recursive=True)
        self.local_output_dir = os.path.join(os.getenv(const.ANALYSIS_OUTPUT_PATH) or os.getcwd(),
                                             const.ADVISOR_ANALYSIS_OUTPUT_DIR,
                                             "profiling_for_cluster_analysis",
                                             os.path.basename(self.collection_path))
        self._tmp_dir = os.path.join(self.local_output_dir, "tmp")
        self._rank_id_local_path = {}
        self._rank_id_list = self._get_rank_id_list()

    @property
    def rank_ids(self):
        return self._rank_id_list

    def download_files_by_pattern(self, file_name_pattern_list):
        logger.debug("Start to download profiling file with file name match the pattern %s", file_name_pattern_list)
        download_files = self._get_download_file_path(file_name_pattern_list)

        src_file_list = [os.path.join(self.collection_path, file) for file in download_files]
        dst_file_list = [os.path.join(self._tmp_dir, file) for file in download_files]

        parallel_download_job = ParallelJob(
            MoxUtils.data_copy,
            list(zip(src_file_list, dst_file_list)),
            "Downloading files for cluster analysis"
        )

        parallel_download_job.start(const.DEFAULT_PROCESSES)

    def download_rank_profiling_files(self, rank_id_list):
        logger.debug("Start to download profiling files for rank %s", rank_id_list)
        for file in self.files:
            for rank_id in rank_id_list:
                if os.path.basename(file) != f"profiler_info_{rank_id}.json":
                    continue

                obs_dir_path = os.path.dirname(os.path.join(self.collection_path, file))
                local_dir_path = os.path.join(self.local_output_dir, os.path.basename(obs_dir_path))
                MoxUtils.data_copy(obs_dir_path, local_dir_path, is_dir=True)
                self._rank_id_local_path[rank_id] = local_dir_path

    def get_cluster_analysis_local_path(self):
        return self._tmp_dir

    def get_rank_profiling_local_path(self, rank_id):
        return self._rank_id_local_path.get(rank_id)

    def remove_tmp_dir(self):
        if os.path.exists(self._tmp_dir):
            shutil.rmtree(self._tmp_dir)

    def _get_rank_id_list(self):
        rank_id_list = []
        for file in self.files:
            match = re.search(const.PROFILER_INFO_FILE_PATTERN, file)
            if match:
                rank_id = int(match.group(1))
                rank_id_list.append(rank_id)
        return sorted(rank_id_list)

    def _get_download_file_path(self, file_name_pattern_list):
        i, j = 0, 0
        rank_file_collector = []
        while i < len(self.files):
            file_path = self.files[i]
            if const.ASCEND_PROFILER_OUTPUT not in file_path.split("/"):
                i += 1
                continue

            index = file_path.split("/").index(const.ASCEND_PROFILER_OUTPUT)
            rank_root_dir = "/".join(file_path.split("/")[:index])

            j = i

            while True:

                if j >= len(self.files) or not self.files[j].startswith(rank_root_dir):
                    i = j
                    break

                for file_name_pattern in file_name_pattern_list:
                    if re.search(file_name_pattern, self.files[j]):
                        rank_file_collector.append(self.files[j])
                j += 1
        return rank_file_collector
