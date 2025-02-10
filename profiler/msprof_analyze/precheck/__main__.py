import os
from copy import deepcopy
import logging

from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.common.logger import add_file_handler, create_logger
from msprof_analyze.precheck.common.utils import cn_now
from msprof_analyze.precheck.manager.args_manager import PrecheckArgsManager
from msprof_analyze.precheck.tools.ssh_utils import run_remote_command
from msprof_analyze.prof_common.path_manager import PathManager


def get_command_tpl():
    cwd = os.getcwd()
    from msprof_analyze.precheck.runner.__main__ import get_conda_envs_info
    _, conda_activate_cmd = get_conda_envs_info()

    EXECUTOR = f'source ~/.bashrc && {conda_activate_cmd} && cd {cwd} && {Constant.MS_PROF_PRECHECK_CMD} start_node'
    ARGS = ('--nnodes={nnodes}', '--nproc_per_node={nproc_per_node}',
            '--node_rank={node_rank}', '--master_addr={master_addr}',
            '--master_port={master_port}',
            '--nproc_per_node={nproc_per_node}',
            '--node_prof_save_dir={node_prof_save_dir}',
            '--master_prof_gather_dir={master_prof_gather_dir}',
            '--task_name={task_name}',
            '--profiling_cmd="{profiling_cmd}"',
            '--output_dir={output_dir}',
            )
    TPL = EXECUTOR + " " + " ".join(ARGS)
    return TPL


def start_precheck(args: PrecheckArgsManager, logger):
    config = dict(
        nnodes=args.nnodes,
        node_rank=-1,
        nproc_per_node=args.nproc_per_node,
        master_addr=args.master_addr,
        master_port=args.master_port,
        node_prof_save_dir=args.node_prof_save_dir,
        master_prof_gather_dir=args.master_prof_gather_dir,
        static=args.static,
        task_name=args.task_name,
        python_path=args.python_path,
        output_dir=args.output_dir,
        profiling_cmd=args.profiling_cmd,
        prof_in_shared_storage=args.prof_in_shared_storage,
    )

    hosts_info = []
    for node_id, host in enumerate(args.host_ips):
        node_config = deepcopy(config)
        node_config['node_rank'] = node_id

        TPL = get_command_tpl()
        cmd = TPL.format(**node_config)
        if node_config.get('static', False) is True:
            cmd += ' --static'
        if node_config.get('prof_in_shared_storage', False) is True:
            cmd += ' --prof_in_shared_storage'

        host_info = {
            "host": host,
            "username": os.getenv('USER'),
            "key_filename": "~/.ssh/id_rsa",
            "command": cmd,
            "port": 22
        }

        if args.host_config_file:
            host_info.update(args.ssh_remote_hosts[host])

        hosts_info.append(host_info)

    logger.info("Starting remote command execution on %d hosts", len(hosts_info))
    run_remote_command(hosts_info)
    logger.info("Precheck main processes have been started on all hosts")


def main(args=None):
    logger = create_logger("profiler.precheck", Constant.LOGGING_LEVEL, use_memory_handler=True)

    PathManager.make_dir_safety(args.task_output_dir)

    timestamp = cn_now().strftime('%Y%m%d_%H%M%S')
    log_filename = f'precheck_{timestamp}.log'
    log_file_path = os.path.join(args.task_output_dir, log_filename)
    PathManager.create_file_safety(log_file_path)
    PathManager.check_path_writeable(log_file_path)

    logger = add_file_handler(logger, log_file_path)
    logger.info("Starting precheck, Precheck log file will be saved at %s", log_file_path)
    logger.info("Precheck arguments: %s", args)

    try:
        start_precheck(args, logger)
    except Exception as e:
        logger.error("Precheck runner failed with error: %s", e, exc_info=Constant.ENABLE_STACKTRACE_LOGGING)
