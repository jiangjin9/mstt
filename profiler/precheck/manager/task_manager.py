import sys
import os
import logging
import argparse
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from analyze.advisor_adaptor import advisor_adaptor
from analyze.module1 import module1
from profiler.prof_common.path_manager import PathManager

logger = logging.getLogger()

class TaskManager:
    ADVISOR='advisor'
    MODULE1='module1'
    supported_analyzer = {
        ADVISOR : advisor_adaptor,
        MODULE1 : module1,
    }

    all_analyzer = list(supported_analyzer.keys())

    @staticmethod
    def add_analyzer(analyzer_name, analyzer_class):

        if analyzer not in TaskManager.supported_analyzer:
            TaskManager.supported_analyzer[analyzer_name] = analyzer_class

    @staticmethod
    def get_analyzer(analyzer_name):
        return TaskManager.supported_analyzer.get(analyzer_name)

    @staticmethod
    def get_result(analyzer_name, input_path, output):

        if analyzer_name not in TaskManager.all_analyzer:
            logger.error("Error analyzer %s, supported analyzer are %s",analyzer_name ,TaskManager.all_analyzer)
            raise ValueError("Error analyzer %s, supported analyzer are %s",analyzer_name ,TaskManager.all_analyzer )
        
        input_profiling_path_real = PathManager.get_realpath(input_path)
        output_path_real = PathManager.get_realpath(output)
        try:
            analyze = TaskManager.get_analyzer(analyzer_name)
            analyzer_instance = analyze()
            result = analyzer_instance.analyze(input_profiling_path=input_profiling_path_real, output_path=output_path_real)
            
        except Exception as e:
            logger.error("%s is skipped when an exception is encountered. The exception is as follows: %s", analyzer_name, e)





def get_args():
    parser = argparse.ArgumentParser(description="Profiler task manager")

    # Add command-line arguments
    parser.add_argument('--input_profiling_path', type=str,
                        default=os.path.abspath("./result/"),
                        help="Path to the input profiling data")
    parser.add_argument('--output_path', type=str, default=os.path.abspath('../result'),
                        help="Path to store the output results")

    return parser.parse_args()


if __name__ == "__main__":
    try:
        # Get arguments from the command line
        args = get_args()

        # Use the command-line arguments or the default values
        input_profiling_path = args.input_profiling_path
        output_path = args.output_path
        # Access all analyzers from the TaskManager
        all_analyzer = TaskManager.all_analyzer

        # Loop through all analyzers and fetch the results
        for analyzer in all_analyzer:
            TaskManager.get_result(analyzer=analyzer, input_profiling_path=input_profiling_path,
                                   output_path=output_path)

    except RuntimeError as error:
        logger.error("[ERROR] {%s}",error)
        