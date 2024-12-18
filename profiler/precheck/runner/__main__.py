import argparse
import subprocess
import sys
import os
import logging
import datetime

from profiler.precheck.common.logger import add_file_handler, create_logger
from profiler.precheck.common.utils import check_file_owner_and_permission, cn_now
from profiler.precheck.manager.args_manager import get_precheck_runner_args
from profiler.precheck.runner.runners import CollectorRunner, AdvisorRunner
from profiler.precheck.manager.distribute_manager import DistributeManager
from profiler.precheck.examples.profiler.profiler_demo import ProfilerRunner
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


def main(args, logger):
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
    if args.profiling_cmd:
        # Build command list
        conda_env, conda_activate_script = get_conda_envs_info()

        profiling_cmd = [
            "/bin/bash", "-c",
            f"source {conda_activate_script} {conda_env} && cd {os.getcwd()} && "
            f"NODE_RANK={dist_config.node_rank} {args.profiling_cmd}"
        ]

        logger.info("Using custom profiling command: %s", ' '.join(profiling_cmd))
        try:
            logger.info("Executing profiling command...")
            subprocess.run(profiling_cmd, check=True, capture_output=False, text=True)
            logger.info("Profiling command completed successfully")
        except subprocess.CalledProcessError as e:
            logger.error("Profiling command failed with error: %s", e, exc_info=False)
            raise RuntimeError("Profiling command failed with error: %s" % e) from e
    else:
        # Use default ProfilerRunner
        ProfilerRunner(prof_res_dir=prof_node_res_dir, is_dynamic=(not args.static), config=dist_config).run()

    # zip and transport to master
    logger.info("Starting collector runner")
    CollectorRunner(src_dir=prof_node_res_dir, des_dir=transporter_res_dir_base, config=dist_config).run()

    # analyse the gathered files
    if dist_config.rank == 0:
        logger.info("Starting advisor runner")
        AdvisorRunner(src_dir=transporter_res_dir_base, des_dir=advisor_res_dir_base, config=dist_config).run()

    logger.info("Completed precheck runner execution")


if __name__ == '__main__':
    logger = create_logger("profiler.precheck", logging.DEBUG, use_memory_handler=True)
    args = get_precheck_runner_args()

    output_dir = os.path.join(args.output_dir, args.task_name)
    PathManager.make_dir_safety(output_dir)

    timestamp = cn_now().strftime('%Y%m%d_%H%M%S')
    log_file_path = os.path.join(output_dir, f'precheck_runner_{timestamp}.log')
    logger = add_file_handler(logger, log_file_path)

    try:
        main(args, logger)
    except Exception as e:
        logger.error("Precheck runner failed with error: %s", e, exc_info=False)
