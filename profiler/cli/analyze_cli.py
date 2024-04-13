import click
import sys
import os
import logging

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "compare_tools"))
sys.path.append(os.path.join(os.path.dirname(os.path.dirname(__file__)), "cluster_analyse"))

from profiler.advisor.utils.tools import CONTEXT_SETTINGS, ClickAliasedGroup
from profiler.advisor.common import constant
from profiler.advisor.utils.utils import debug_option
from profiler.advisor.common.module_lib import AnalysisScope
from profiler.advisor.interface.interface import Interface

logger = logging.getLogger()


def _analyze(dimensions, **kwargs):
    is_inference = kwargs.get("is_inference", False)
    user_input_mode = kwargs.get("mode")
    result_list = []
    job_list = []

    for dimension in dimensions:

        valid_modes = AnalysisScope.analyzer_list(dimension, is_inference)
        if not valid_modes:
            logger.info("Skip analysis of dimension %s, no analyzer", dimension)
            continue
        if user_input_mode and user_input_mode not in valid_modes:
            logger.error("Got error mode %s for analysis dimension %s, optionals are %s", user_input_mode, dimension,
                         valid_modes)
            continue

        analysis_modes = [user_input_mode] if user_input_mode else valid_modes

        for mode in analysis_modes:
            interface = Interface(**kwargs)
            job_list.append((dimension, mode, interface))

    for i, (dimension, mode, interface) in enumerate(job_list[::-1]):
        result_list.append(
            interface.get_result(dimension, mode, render_html=i == len(job_list) - 1, is_inference=is_inference))

    for result in result_list[::-1]:
        if result and hasattr(result, "show"):
            result.show()
            break


@click.group(name="analyze", cls=ClickAliasedGroup)
def analyze_cli(**kwargs):
    """Analyze profiling datasets and give performance optimization suggestion."""
    pass


@analyze_cli.command(context_settings=CONTEXT_SETTINGS,
                     name="all",
                     short_help='Analyze timeline, operators and graph.')
@click.option('--profiling_path', '-d', 'profiling_path', type=click.Path(), required=True,
              help='path of trace_view.json in profiling')
@click.option('--benchmark_profiling_path', '-bp', 'benchmark_profiling_path', type=click.Path())
@click.option('--cann_version', '-cv', 'cann_version',
              type=click.Choice(constant.SUPPORTED_CANN_VERSION, case_sensitive=False),
              default=constant.DEFAULT_CANN_VERSION,
              help='The CANN software version, which can be viewed by executing the following command: '
                   '"cat /usr/local/Ascend/ascend-toolkit/latest/aarch64-linux/ascend_toolkit_install.info"')
@click.option('--torch_version', '-tv', 'torch_version',
              type=click.Choice(constant.SUPPORTED_TORCH_VERSION, case_sensitive=False),
              default=constant.DEFAULT_TORCH_VERSION,
              help='The runtime torch version, which can be detected by exec command "pip show torch"')
@click.option('--is_inference', is_flag=True)
@debug_option
def analyze_all(**kwargs) -> None:
    # 当前compare_tools必须输入两个profiling路径，att-advisor有等价功能支持输入一个Profiling路径，后续替换成对应实现
    if not kwargs.get("benchmark_profiling_path"):
        kwargs["benchmark_profiling_path"] = kwargs.get("profiling_path")

    _analyze(AnalysisScope.supported_dims, **kwargs)


@analyze_cli.command(context_settings=CONTEXT_SETTINGS,
                     name="communication",
                     short_help='Analyze timeline, operators and graph.')
@click.option('--profiling_path', '-d', 'profiling_path', type=click.Path(), required=True,
              help='path of trace_view.json in profiling')
@click.option('--benchmark_profiling_path', '-bp', 'benchmark_profiling_path', type=click.Path())
@click.option('--cann_version', '-cv', 'cann_version',
              type=click.Choice(constant.SUPPORTED_CANN_VERSION, case_sensitive=False),
              default=constant.DEFAULT_CANN_VERSION,
              help='The CANN software version, which can be viewed by executing the following command: '
                   '"cat /usr/local/Ascend/ascend-toolkit/latest/aarch64-linux/ascend_toolkit_install.info"')
@click.option('--torch_version', '-tv', 'torch_version',
              type=click.Choice(constant.SUPPORTED_TORCH_VERSION, case_sensitive=False),
              default=constant.DEFAULT_TORCH_VERSION,
              help='The runtime torch version, which can be detected by exec command "pip show torch"')
@click.option('--mode', '-m', 'mode', default=None)
@click.option('--is_inference', is_flag=True)
@debug_option
def analyze_communication(**kwargs) -> None:
    _analyze(["communication"], **kwargs)


@analyze_cli.command(context_settings=CONTEXT_SETTINGS,
                     name="scheduling",
                     short_help='Analyze timeline, operators and graph.')
@click.option('--profiling_path', '-d', 'profiling_path', type=click.Path(), required=True,
              help='path of trace_view.json in profiling')
@click.option('--benchmark_profiling_path', '-bp', 'benchmark_profiling_path', type=click.Path())
@click.option('--cann_version', '-cv', 'cann_version',
              type=click.Choice(constant.SUPPORTED_CANN_VERSION, case_sensitive=False),
              default=constant.DEFAULT_CANN_VERSION,
              help='The CANN software version, which can be viewed by executing the following command: '
                   '"cat /usr/local/Ascend/ascend-toolkit/latest/aarch64-linux/ascend_toolkit_install.info"')
@click.option('--torch_version', '-tv', 'torch_version',
              type=click.Choice(constant.SUPPORTED_TORCH_VERSION, case_sensitive=False),
              default=constant.DEFAULT_TORCH_VERSION,
              help='The runtime torch version, which can be detected by exec command "pip show torch"')
@click.option('--mode', '-m', 'mode', default=None)
@click.option('--is_inference', is_flag=True)
@debug_option
def analyze_scheduling(**kwargs) -> None:
    _analyze(["scheduling"], **kwargs)


@analyze_cli.command(context_settings=CONTEXT_SETTINGS,
                     name="computing",
                     short_help='Analyze timeline, operators and graph.')
@click.option('--profiling_path', '-d', 'profiling_path', type=click.Path(), required=True,
              help='path of trace_view.json in profiling')
@click.option('--benchmark_profiling_path', '-bp', 'benchmark_profiling_path', type=click.Path())
@click.option('--cann_version', '-cv', 'cann_version',
              type=click.Choice(constant.SUPPORTED_CANN_VERSION, case_sensitive=False),
              default=constant.DEFAULT_CANN_VERSION,
              help='The CANN software version, which can be viewed by executing the following command: '
                   '"cat /usr/local/Ascend/ascend-toolkit/latest/aarch64-linux/ascend_toolkit_install.info"')
@click.option('--torch_version', '-tv', 'torch_version',
              type=click.Choice(constant.SUPPORTED_TORCH_VERSION, case_sensitive=False),
              default=constant.DEFAULT_TORCH_VERSION,
              help='The runtime torch version, which can be detected by exec command "pip show torch"')
@click.option('--mode', '-m', 'mode', default=None)
@click.option('--is_inference', is_flag=True)
@debug_option
def analyze_computing(**kwargs) -> None:
    _analyze(["computing"], **kwargs)
