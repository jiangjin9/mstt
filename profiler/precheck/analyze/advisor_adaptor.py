import sys
import os
import logging
from pathlib import Path
sys.path.append("../../..")
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "compare_tools"))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "cluster_analyse"))

from profiler.advisor.analyzer.analyzer_controller import AnalyzerController
from profiler.advisor.interface.interface import Interface
from profiler.prof_common.path_manager import PathManager

logger = logging.getLogger()
logging.basicConfig(level=logging.INFO)

class advisor_adaptor:
    def __init__(self):
         pass
    
    @staticmethod
    def _check_profiling_path_valid(profiling_path):
        PathManager.input_path_common_check(profiling_path)
        PathManager.check_path_owner_consistent(profiling_path)
        if not Path(profiling_path).exists():
            logger.error(" Invalid profiling path: %s", profiling_path)
            return False
        return True
    
    @staticmethod
    def _check_output_path_valid(output_path):
        if not output_path:
            return False

        if not os.path.exists(output_path):
            return PathManager.make_dir_safety(output_path)

        PathManager.check_input_directory_path(output_path)
        PathManager.input_path_common_check(output_path)
        return PathManager.check_path_owner_consistent(output_path)

    def analyze(self, input_profiling_path, output_path):
        if self._check_profiling_path_valid(input_profiling_path) and self._check_output_path_valid(output_path):
            try:
                reduced_dimensions=Interface.all_dimension[:-1]#advisor 默认调用全部功能，此方法不需要compare功能，故对列表进行处理
                AnalyzerController().do_analysis(dimensions=reduced_dimensions, 
                                                profiling_path=input_profiling_path, 
                                                benchmark_profiling_path=None, 
                                                output_path=output_path,
                                                )
            except RuntimeError as e:
                    logger.error("RuntimeError during analysis: %s", e)
            except Exception as e:
                    logger.error("Unexpected error during analysis: %s", e)
        else:
            logger.error("Invalid paths provided; analysis aborted.")
