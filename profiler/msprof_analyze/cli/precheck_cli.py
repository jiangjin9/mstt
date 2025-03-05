#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2024, Huawei Technologies Co., Ltd.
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
import sys
import ipaddress
import logging
from functools import wraps

import click

from msprof_analyze.prof_common.path_manager import PathManager

logger = logging.getLogger(__name__)
CONTEXT_SETTINGS = dict(help_option_names=['-H', '-h', '--help'])


@click.group(context_settings=CONTEXT_SETTINGS)
def precheck_cli():
    """Profiler precheck tool"""
    pass


def common_options(f):
    """Common options for both precheck and runner commands"""

    @wraps(f)
    def wrapper(*args, **kwargs):
        return f(*args, **kwargs)

    wrapper = click.option('--master_addr', required=True,
                           help='IP address of the master node (first node in the cluster)')(wrapper)
    wrapper = click.option('--master_port', type=int, default=29500,
                           help='Port on the master node for communication. Default is 29500')(wrapper)
    wrapper = click.option('--nnodes', type=int, required=True,
                           help='Total number of nodes in the distributed setup')(wrapper)
    wrapper = click.option('--nproc_per_node', type=int, required=True,
                           help='Number of processes to run per node')(wrapper)
    wrapper = click.option('--node_prof_save_dir', default='', callback=PathManager.expanduser_for_cli,
                           help='Directory for saving node profiling data')(wrapper)
    wrapper = click.option('--master_prof_gather_dir', default='', callback=PathManager.expanduser_for_cli,
                           help='Directory for saving gathered profiling data in master node')(wrapper)
    wrapper = click.option('--output_dir', default='./output', callback=PathManager.expanduser_for_cli,
                           help='Directory to save profiling dump data, logs, and advisor reports')(wrapper)
    wrapper = click.option('--task_name', default='',
                           help='Name of the task or experiment')(wrapper)
    wrapper = click.option('--static', is_flag=True,
                           help='If set, run profiling in static mode')(wrapper)
    wrapper = click.option('--profiling_cmd', default="",
                           help='Command to run the profiler script')(wrapper)
    wrapper = click.option('--prof_in_shared_storage', is_flag=True,
                           help='If set, skip data collection as profiling data is in shared storage')(wrapper)
    return wrapper


def validate_ip_list(ctx, param, value):
    if not value:
        return []
    try:
        ips = [ip.strip() for ip in value.split(',')]
        # Validate each IP
        for ip in ips:
            ipaddress.ip_address(ip)
        return ips
    except ValueError as e:
        raise click.BadParameter(f'Invalid IP address in list: {e}')


@precheck_cli.command(context_settings=CONTEXT_SETTINGS,
                      name="start_all",
                      short_help='Start precheck on all nodes via ssh')
@common_options
@click.option('--host_ips',
              callback=validate_ip_list,
              help='Comma-separated list of IP addresses for nodes in distributed training (e.g., "192.168.1.1,192.168.1.2")')
@click.option('--python_path', default=sys.executable, callback=PathManager.expanduser_for_cli,
              help='Path to the Python interpreter')
@click.option('--host_config_file', default='', callback=PathManager.expanduser_for_cli,
              help='Path to the host configuration file (CSV format with node connection details)')
def precheck_start_all(**kwargs):
    """Run precheck command"""
    # Add validation
    if not kwargs.get('host_ips') and not kwargs.get('host_config_file'):
        raise click.UsageError('Either --host_ips or --host_config_file must be specified')

    if kwargs.get('host_ips') and kwargs.get('host_config_file'):
        raise click.UsageError('Cannot specify both --host_ips and --host_config_file')

    from msprof_analyze.precheck.manager.args_manager import PrecheckArgsManager
    from msprof_analyze.precheck.__main__ import main as precheck_main

    args = PrecheckArgsManager(type('Args', (), kwargs))
    click.echo(args)
    precheck_main(args)


@precheck_cli.command(context_settings=CONTEXT_SETTINGS,
                      name="start_node",
                      short_help='Start one node precheck, if your nnodes > 1, you need to run this command on each node')
@common_options
@click.option('--node_rank', type=int, required=True,
              help='Rank of the current node')
def precheck_start_node(**kwargs):
    """Run precheck runner command"""
    from msprof_analyze.precheck.manager.args_manager import PrecheckRunnerArgsManager
    from msprof_analyze.precheck.runner.__main__ import main as runner_main

    args = PrecheckRunnerArgsManager(type('Args', (), kwargs))
    click.echo(args)

    runner_main(args)


@precheck_cli.command(context_settings=CONTEXT_SETTINGS,
                      name="env",
                      short_help='execute environment precheck')
@click.option('--nproc_per_node', type=int, required=True,
              help='Number of processes to run per node')
@click.option('--nnodes', type=int, required=True,
              help='Total number of nodes in the distributed setup')
@click.option('--node_rank', type=int, required=True,
              help='Rank of the current node')
@click.option('--master_addr', type=str, required=False,
              help='IP address of the master node', default="localhost")
@click.option('--master_port', type=int, required=False,
              help='Port on the master node for communication', default=6000)
@click.option('--tensor-model-parallel-size', type=int, required=False,
              help='Degree of tensor parallelism', default=1)
@click.option('--pipeline-model-parallel-size', type=int, required=False,
              help='Degree of pipeline parallelism', default=1)
@click.option('--context-parallel-size', type=int, required=False,
              help='Degree of context parallelism', default=1)
@click.option('--expert-model-parallel-size', type=int, required=False,
              help='Degree of expert parallelism', default=1)
@click.option('--output', type=str, required=False,
              help='Output path', default="./output")
@click.option('--check-type', type=str, required=False,
              help='Environment precheck type', default="all")
@click.option('--no-shared-storage', is_flag=True, required=False,
              help='shared storage')
def environment_precheck(**kwargs):
    from msprof_analyze.precheck.precheck import Precheck

    click.echo(kwargs)
    Precheck.start_env_precheck(**kwargs)


if __name__ == '__main__':
    precheck_cli()