import json
import os
import logging
from copy import deepcopy

logger = logging.getLogger(__name__)

DEFAULT_DP_CONFIG = {
    "activities": ["CPU", "NPU"],
    "prof_dir": "./prof_result",
    "analyse": False,
    "record_shapes": False,
    "profile_memory": False,
    "with_stack": False,
    "with_flops": False,
    "with_modules": False,
    "active": 1,
    "is_rank": False,
    "rank_list": [],
    "experimental_config": {
        "profiler_level": "Level0",
        "aic_metrics": "AiCoreNone",
        "l2_cache": False,
        "op_attr": False,
        "gc_detect_threshold": None,
        "data_simplification": True,
        "record_op_args": False,
        "export_type": "text",
        "msprof_tx": False
    }
}


def _get_prof_config_json(prof_dp_path):
    prof_config_json = os.path.join(prof_dp_path, "profiler_config.json")
    return prof_config_json


def _set_default_prof_config(prof_config_json):
    with open(prof_config_json, "w") as f:
        json.dump(DEFAULT_DP_CONFIG, f, indent=4)


def get_dynamic_prof_config_path():
    cwd = os.path.dirname(os.path.realpath(__file__))
    prof_dp_path = os.path.join(cwd, './local_config/config_dynamic')

    prof_config_json = _get_prof_config_json(prof_dp_path)
    os.makedirs(os.path.dirname(prof_config_json), exist_ok=True)

    if not os.path.exists(prof_config_json):
        _set_default_prof_config(prof_config_json)
        logger.info("Created default dynamic profiler config file at {}".format(prof_config_json))

    return prof_dp_path


def start_dynamic_profiler(prof_dp_path, prof_save_dir):
    prof_config_json = _get_prof_config_json(prof_dp_path)
    if prof_save_dir is not None:
        if not os.path.exists(prof_config_json):
            data = deepcopy(DEFAULT_DP_CONFIG)
        else:
            with open(prof_config_json, 'r') as f:
                data = json.load(f)
        data['prof_dir'] = prof_save_dir

        with open(prof_config_json, 'w') as f:
            json.dump(data, f, indent=4)

    logger.info('has started dynamic profiling')
