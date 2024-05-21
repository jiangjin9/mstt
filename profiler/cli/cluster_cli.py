import ast
import click
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from profiler.advisor.utils.tools import CONTEXT_SETTINGS, ClickAliasedGroup
from profiler.advisor.utils.utils import debug_option
from profiler.cluster_analyse.common_func.constant import Constant
from profiler.cluster_analyse.cluster_analysis import ClusterAnalysis


@click.command(context_settings=CONTEXT_SETTINGS,
                     name="cluster",
                     short_help='The analysis of cluster profiling data')
@click.option('--profiling_path', '-d', 'base_profiling_path', type=click.Path(), required=True,
              help='profiling data path')
@click.option('--mode', '-m', 'mode', type=click.Choice(['all', 'communication_time', 'communication_matrix']),
                        default='all', help="different analysis mode")
@debug_option
def cluster_cli(**kwargs) -> None:
    parameter = {
        Constant.COLLECTION_PATH: kwargs.get("base_profiling_path"),
        Constant.ANALYSIS_MODE: kwargs.get("mode")
    }
    ClusterAnalysis(parameter).run()
