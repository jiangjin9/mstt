import os
import subprocess
import zipfile
import glob
import logging

from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.manager.distribute_manager import DistributeManager
from msprof_analyze.precheck.tools.archive_utils import create_archive, extract_archive, ArchiveConfig, \
    compare_directory_with_archive
from msprof_analyze.prof_common.path_manager import PathManager

logger = logging.getLogger(__name__)


class AdvisorRunner:
    def __init__(self, src_dir, des_dir, config: DistributeManager, *args, **kwargs):
        self.src_dir = src_dir
        self.dest_dir = des_dir
        self.config = config
        self.is_shared_storage = kwargs.get('is_shared_storage', False)

        logger.info('%s init, args: %s, kwargs: %s', self.__class__.__name__, args, kwargs)
        self.archive_extract_dir = os.path.join(self.dest_dir, 'prof_unzipped')

    def prepare_analysis_dir(self):
        """Prepare directory for analysis, either by extracting archives or using source directly"""
        if self.is_shared_storage:
            logger.info("Using shared storage directory directly: %s", self.src_dir)
            return self.src_dir

        logger.info("Preparing analysis directory by extracting archives")
        PathManager.make_dir_safety(self.archive_extract_dir)

        archives_found = False
        for root, _, files in os.walk(self.src_dir):
            for file in files:
                if any(file.endswith(ext) for ext in ['.zip', '.tar', '.tar.gz', '.tgz', ]):
                    archives_found = True
                    archive_path = os.path.join(root, file)
                    logger.info("Extracting archive: %s", archive_path)
                    extract_archive(archive_path, self.archive_extract_dir)

        if not archives_found:
            logger.info("No archives found in %s, using source directory directly", self.src_dir)
            return self.src_dir

        return self.archive_extract_dir

    def run(self):
        if self.config.node_rank == 0 and self.config.local_rank == 0:
            analysis_dir = self.prepare_analysis_dir()
            self.run_analyzer(analysis_dir)

    def run_analyzer(self, analysis_dir):
        """Find and process ascend_pt files in the analysis directory"""

        def call_analyzer(input_profiling_path, output_path):
            from msprof_analyze.precheck.manager.task_manager import TaskManager
            all_analyzer = TaskManager.all_analyzer
            for analyzer in all_analyzer:
                TaskManager.get_result(analyzer_name=analyzer,
                                       input_path=input_profiling_path,
                                       output=output_path)

        ascend_pt_dirs = glob.glob(os.path.join(analysis_dir, "*_ascend_pt"), recursive=False)

        if ascend_pt_dirs:
            logger.info("Found %d ascend_pt directories in %s:", len(ascend_pt_dirs), analysis_dir)
            for ascend_pt_dir in ascend_pt_dirs:
                logger.debug("Found ascend_pt directory: %s", ascend_pt_dir)

            call_analyzer(analysis_dir, self.dest_dir)
        else:
            logger.warning("No ascend_pt files found in %s", analysis_dir)


class CollectorRunner:
    def __init__(self, src_dir, des_dir, config: DistributeManager):
        self.src_dir = os.path.abspath(src_dir)
        self.des_dir = os.path.abspath(des_dir)
        self.config = config

        logger.info('%s init', self.__class__.__name__)

    @staticmethod
    def zip_directory(src_dir):
        """Zip the specified directory."""
        zip_file_path = f"{src_dir}.zip"

        logger.info('Start zipping directory %s to %s', src_dir, zip_file_path)

        # Check if zip file already exists and contents match
        if os.path.exists(zip_file_path):
            logger.info('Found existing zip file: %s', zip_file_path)
            logger.info('Comparing contents with source directory...')

            if compare_directory_with_archive(src_dir, zip_file_path):
                logger.info('Existing zip matches source - reusing zip file')
                return zip_file_path

            logger.info('Existing zip differs from source - creating new zip')

        # Create new zip file
        create_archive(ArchiveConfig(
            src_dir=src_dir,
            output_path=zip_file_path,
            whitelist=Constant.PROFILER_FILE_PATTERNS,
            use_regex=True,
            regex_fullmatch=False,
        ))

        logger.info('Successfully created new zip file %s', zip_file_path)

        return zip_file_path

    def run(self):
        zip_file = self.zip_directory(self.src_dir)

        self.transport(zip_file)

    def transport(self, zip_file):
        """Transport the zip file to the destination."""

        def run_collector(input_file_dir, output_file_dir: str, config: DistributeManager):
            args_dict = {
                "input_file_dir": input_file_dir,
                "output_file_dir": output_file_dir,
                "nnodes": config.nnodes,
                "node_rank": config.node_rank,
                "master_addr": config.master_addr,
                "master_port": config.master_port,
                "master_rank_num": Constant.COLLECTOR_MASTER_RANK_NUM,
                "split_file_size": Constant.COLLECTOR_SPLIT_FILE_SIZE,
                "time_out": Constant.COLLECTOR_DEFAULT_TIMEOUT,
                "log_file": None
            }

            from msprof_analyze.precheck.collect.collector import Collector
            Collector().run(args_dict)

        run_collector(zip_file, self.des_dir, self.config)

        if self.config.node_rank == 0 or self.config.master_addr in Constant.LOCALHOST_ADDRESSES:
            mv_command = ['cp', zip_file, self.des_dir]
            logger.info("[rank=%s] %s", self.config.rank, mv_command)
            subprocess.run(mv_command, check=True)
        else:
            pass

        logger.info("[rank=%s] Successfully transferred %s to %s", self.config.rank, zip_file, self.des_dir)
