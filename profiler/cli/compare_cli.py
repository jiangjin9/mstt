import ast
import click
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from profiler.advisor.utils.tools import CONTEXT_SETTINGS, ClickAliasedGroup
from profiler.advisor.utils.utils import debug_option
from profiler.advisor.common.timeline.event import AdvisorDict
from profiler.compare_tools.compare_backend.comparison_generator import ComparisonGenerator


@click.group(name="compare", cls=ClickAliasedGroup)
def compare_cli(**kwargs):
    """Query operator details from timeline."""
    pass


@compare_cli.command(context_settings=CONTEXT_SETTINGS,
                     name="profiling",
                     short_help='Analyze timeline for specific operator and report detail code stacks.')
@click.option('--profiling_path', '-d', 'base_profiling_path', type=click.Path(), required=True,
              help='path of trace_view.json in profiling')
@click.option('--benchmark_profiling_path', '-bp', 'comparison_profiling_path', type=click.Path())
@click.option('--enable_profiling_compare', is_flag=True)
@click.option('--enable_operator_compare', is_flag=True)
@click.option('--enable_memory_compare', is_flag=True)
@click.option('--enable_communication_compare', is_flag=True)
@click.option('--output_path', '-o', 'output_path', type=click.Path())
@click.option('--max_kernel_num', 'max_kernel_num', type=int, help="每个torch op的kernel数量限制")
@click.option('--op_name_map', type=dict, default={}, help="配置GPU与NPU等价的算子名称映射关系，以字典的形式传入", required=False)
@click.option('--use_input_shape', is_flag=True)
@click.option('--gpu_flow_cat', type=str, default='', help="gpu flow event的分类标识")
@debug_option
def compare_profiling(**kwargs) -> None:
    args = AdvisorDict(kwargs)
    ComparisonGenerator(args).run()
