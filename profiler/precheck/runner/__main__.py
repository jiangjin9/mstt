import argparse
import subprocess
import sys
import os
import logging

from profiler.precheck.common.constant import Constant
from profiler.precheck.common.logger import add_file_handler, create_logger
from profiler.precheck.common.utils import check_file_owner_and_permission, cn_now
from profiler.precheck.manager.args_manager import PrecheckRunnerArgsManager
from profiler.precheck.runner.runners import CollectorRunner, AdvisorRunner
from profiler.precheck.manager.distribute_manager import DistributeManager
from profiler.prof_common.path_manager import PathManager


def get_conda_envs_info(python_path=sys.executable):
    """
    Extracts the conda environment name and the path to the conda activation script from the given Python exe path.

    Args:
        python_path (str): The path to the Python executable.

    Returns:
        tuple: A tuple containing the conda environment name and the path to the conda activation script.

    Raises:
        RuntimeError: If the Python executable is not running within a conda environment
    """
    # The python executable should be in a path like /path/of/conda_base/envs/env_name/bin/python
    CONDA_ENV_BASE_BIAS = 4
    path_splits = python_path.rsplit(os.path.sep, CONDA_ENV_BASE_BIAS)
    if len(path_splits) != CONDA_ENV_BASE_BIAS + 1:
        raise RuntimeError("Python executable is not running within a conda environment.")

    conda_base_path, envs_str, conda_env, _, _ = path_splits

    if envs_str != 'envs':
        raise RuntimeError("Python executable is not running within a conda environment.")

    # Get conda activate script
    conda_activate_script = os.path.join(conda_base_path, "bin", "activate")

    check_file_owner_and_permission(conda_activate_script)

    return conda_env, conda_activate_script


def start_precheck_runner(args: PrecheckRunnerArgsManager, logger: logging.Logger):
    logger.info("Starting precheck runner with arguments: %s", args)

    dist_config = DistributeManager(args)
    logger.info("Command line arguments: %s", sys.argv)
    logger.info("Distributed configuration: %s", dist_config)

    profiler_res_dir_base = args.node_prof_save_dir
    transporter_res_dir_base = args.master_prof_gather_dir
    advisor_res_dir_base = args.master_prof_gather_dir

    PathManager.make_dir_safety(profiler_res_dir_base)
    PathManager.make_dir_safety(transporter_res_dir_base)
    PathManager.make_dir_safety(advisor_res_dir_base)

    prof_node_res_dir = profiler_res_dir_base
    logger.info("Profiler results directory: %s", prof_node_res_dir)

    # start profiling
    logger.info("Starting profiler runner")
    conda_env, conda_activate_script = get_conda_envs_info()

    profiler_example_name = Constant.DEFAULT_PROFILING_COMMANDS.get(args.profiling_cmd, None)
    if profiler_example_name is None:
        profiling_cmd = [
            "/bin/bash", "-c",
            f"source {conda_activate_script} {conda_env} && cd {os.getcwd()} && "
            f"MASTER_ADDR={dist_config.master_addr} MASTER_PORT={dist_config.master_port} "
            f"NNODES={dist_config.nnodes} NODE_RANK={dist_config.node_rank} "
            f"NPROC_PER_NODE={dist_config.nproc_per_node} "
            f"{args.profiling_cmd}"
        ]
    else:
        profiler_example_base = os.path.join(os.path.dirname(os.path.dirname(__file__)), "examples", "profiler", )

        profiling_cmd = [
            "/bin/bash", "-c",
            f"source {conda_activate_script} {conda_env} && cd {os.getcwd()} && "
            f"torchrun "
            f"--master_addr={dist_config.master_addr} "
            f"--master_port={dist_config.master_port} "
            f"--nproc_per_node={dist_config.nproc_per_node} "
            f"--nnodes={dist_config.nnodes} "
            f"--node_rank={dist_config.node_rank} "
            f"{os.path.join(profiler_example_base, 'train_with_profiler.py')} "
            f"--example_name {profiler_example_name} "
            f"--prof_output_dir {prof_node_res_dir}"
            + (" --static" if args.static else "")
        ]

    logger.info("Using custom profiling command: %s", ' '.join(profiling_cmd))
    try:
        logger.info("Executing profiling command...")
        subprocess.run(profiling_cmd, check=True, capture_output=False, text=True)
        logger.info("Profiling command completed successfully")
    except subprocess.CalledProcessError as e:
        logger.error("Profiling command failed with error: %s", e, exc_info=Constant.ENABLE_STACKTRACE_LOGGING)
        raise

    # zip and transport to master
    logger.info("Starting collector runner")
    CollectorRunner(src_dir=prof_node_res_dir, des_dir=transporter_res_dir_base, config=dist_config).run()

    # analyse the gathered files
    if dist_config.rank == 0:
        logger.info("Starting advisor runner")
        AdvisorRunner(src_dir=transporter_res_dir_base, des_dir=advisor_res_dir_base, config=dist_config).run()

    logger.info("Completed precheck runner execution")


def main(args=None):
    logger = create_logger("profiler.precheck", logging.DEBUG, use_memory_handler=True)

    output_dir = os.path.join(args.output_dir, args.task_name)
    PathManager.make_dir_safety(output_dir)

    timestamp = cn_now().strftime('%Y%m%d_%H%M%S')
    log_file_path = os.path.join(output_dir, f'precheck_runner_{timestamp}.log')
    logger = add_file_handler(logger, log_file_path)

    try:
        start_precheck_runner(args, logger)
    except Exception as e:
        logger.error("Precheck runner failed with error: %s", e, exc_info=Constant.ENABLE_STACKTRACE_LOGGING)

