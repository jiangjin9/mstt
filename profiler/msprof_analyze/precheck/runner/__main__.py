import subprocess
import sys
import os
import logging

from msprof_analyze.precheck.common.constant import Constant
from msprof_analyze.precheck.common.logger import add_file_handler, create_logger
from msprof_analyze.precheck.common.utils import check_file_owner_and_permission, cn_now
from msprof_analyze.precheck.manager.args_manager import PrecheckRunnerArgsManager
from msprof_analyze.precheck.runner.runners import CollectorRunner, AdvisorRunner
from msprof_analyze.precheck.manager.distribute_manager import DistributeManager
from msprof_analyze.prof_common.path_manager import PathManager

logging.basicConfig(level=Constant.LOGGING_LEVEL)
logger = create_logger("msprof_analyze.precheck", Constant.LOGGING_LEVEL, use_memory_handler=True)


def get_conda_envs_info(python_path=sys.executable):
    """
    Get the conda environment activation command based on Python executable path.
    For non-conda environments, returns source ~/.bashrc command.

    Args:
        python_path (str): The path to the Python executable.

    Returns:
        tuple: A tuple containing (env_name, activation_command).
               For conda: (env_name, "source /path/to/conda/bin/activate env_name")
               For non-conda: (None, "source ~/.bashrc")
    """
    try:
        # Check if we're in a conda environment using CONDA_PREFIX
        conda_prefix = os.environ.get('CONDA_PREFIX')
        if conda_prefix:
            conda_env = os.path.basename(conda_prefix)
            conda_base = os.path.dirname(os.path.dirname(conda_prefix)) if 'envs' in conda_prefix else conda_prefix
            activate_script = os.path.join(conda_base, "bin", "activate")

            if os.path.exists(activate_script):
                check_file_owner_and_permission(activate_script)
                return conda_env, f"source {activate_script} {conda_env}"

        # Fallback to path-based detection
        CONDA_ENV_BASE_BIAS = 4
        path_splits = python_path.rsplit(os.path.sep, CONDA_ENV_BASE_BIAS)

        if len(path_splits) == CONDA_ENV_BASE_BIAS + 1:
            conda_base_path, envs_str, conda_env, _, _ = path_splits

            if envs_str == 'envs':
                activate_script = os.path.join(conda_base_path, "bin", "activate")
                if os.path.exists(activate_script):
                    check_file_owner_and_permission(activate_script)
                    return conda_env, f"source {activate_script} {conda_env}"

        return None, "source ~/.bashrc"

    except Exception as e:
        logger.warning("Failed to get conda environment info: %s. Falling back to source ~/.bashrc", str(e))
        return None, "source ~/.bashrc"


def start_precheck_runner(args: PrecheckRunnerArgsManager):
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
    env_name, conda_activate_cmd = get_conda_envs_info()
    if env_name is None:
        logger.warning("No conda environment found. Using system environment.")
    else:
        logger.info("Using conda environment: %s", env_name)

    profiler_example_name = Constant.DEFAULT_PROFILING_COMMANDS.get(args.profiling_cmd, None)
    if profiler_example_name is None:
        profiling_cmd = [
            "/bin/bash", "-ic",
            f"{conda_activate_cmd} && cd {os.getcwd()} && "
            f"MASTER_ADDR={dist_config.master_addr} MASTER_PORT={dist_config.master_port} "
            f"NNODES={dist_config.nnodes} NODE_RANK={dist_config.node_rank} "
            f"NPROC_PER_NODE={dist_config.nproc_per_node} "
            f"{args.profiling_cmd}"
        ]
    else:
        profiler_example_base = os.path.join(os.path.dirname(os.path.dirname(__file__)), "examples", "profiler", )

        profiling_cmd = [
            "/bin/bash", "-ic",
            f"{conda_activate_cmd} && cd {os.getcwd()} && "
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
    if args.prof_in_shared_storage:
        logger.info("Skipping data collection as profiling data is in shared storage")
        prof_gather_dir = prof_node_res_dir
    else:
        logger.info("Starting collector runner")
        CollectorRunner(src_dir=prof_node_res_dir, des_dir=transporter_res_dir_base, config=dist_config).run()
        prof_gather_dir = transporter_res_dir_base

    # analyse the gathered files
    if dist_config.rank == 0:
        logger.info("Starting advisor runner")
        AdvisorRunner(
            src_dir=prof_gather_dir,
            des_dir=advisor_res_dir_base,
            config=dist_config,
            is_shared_storage=args.prof_in_shared_storage
        ).run()

    logger.info("Completed precheck runner execution")


def main(args=None):
    global logger
    output_dir = os.path.join(args.output_dir, args.task_name)
    PathManager.make_dir_safety(output_dir)

    timestamp = cn_now().strftime('%Y%m%d_%H%M%S')
    log_file_path = os.path.join(output_dir, f'precheck_runner_{timestamp}.log')
    logger = add_file_handler(logger, log_file_path)

    try:
        start_precheck_runner(args)
    except Exception as e:
        logger.error("Precheck runner failed with error: %s", e, exc_info=Constant.ENABLE_STACKTRACE_LOGGING)
