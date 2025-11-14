#  Copyright (c) 2025 Huawei Technologies Co., Ltd.
#  #
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================
import json
import subprocess
from pathlib import Path

from common.exception import InValidRequestException
from configs.log import app_logger
from service.project import query_project_by_id


def _read_ops_prototype(ops_prototype_file):
    try:
        with open(ops_prototype_file, "r", encoding='utf-8') as f:
            ops_data = json.load(f)

        if isinstance(ops_data, list) and len(ops_data) > 0:
            op_info = ops_data[0]
        else:
            op_info = ops_data

        op_name = op_info.get("op")
        op_class = op_info.get("op_class")

        if not op_name or not op_class:
            app_logger.error("Invalid op prototype: op_name or op_class is empty")
            raise InValidRequestException("Invalid op prototype: op_name or op_class is empty")

        return op_name, op_class
    except Exception as e:
        app_logger.error(f"Invalid op prototype: {e}")
        raise InValidRequestException("Invalid op prototype: {e}")


def _execute_assistant_script(project_path, op_class, op_name):
    try:
        assistant_script = project_path / "scripts" / "assistant.py"

        cmd = [
            "python", str(assistant_script),
            "opgen",
            f"--op_name={op_name}",
            f"--op_class={op_class}",
        ]

        app_logger.debug(f"executing assistant script: {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=project_path, capture_output=True, text=True, check=True)

        app_logger.debug(f"STDOUT: {result.stdout}")
        return True
    except subprocess.CalledProcessError as e:
        app_logger.error(f"Error executing assistant script: {e.stderr}")
        raise Exception("Error executing assistant script: {e.stderr}") from e
    except Exception as e:
        app_logger.error(f"Unexpect error when executing assistant script: {e}")
        raise Exception("Unexpect error when executing assistant script: {e}") from e


def _execute_msopgen(project_path, op_class, op_name, ops_prototype_file):
    try:
        op_class_dir = project_path / op_class
        op_class_dir.mkdir(exist_ok=True)
        core_v = "310P3"

        cmd = [
            "msopgen",
            "-i", str(ops_prototype_file),
            "-c", f"ai_core-ascend{core_v}",
            "-lan", "cpp",
            "-out", op_name
        ]

        app_logger.debug(f"executing msopgen script: {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=op_class_dir, capture_output=True, text=True, check=True)

        app_logger.debug(f"STDOUT: {result.stdout}")
        return True
    except subprocess.CalledProcessError as e:
        app_logger.error(f"Error executing msopgen: {e.stderr}")
        raise Exception("Error executing msopgen: {e.stderr}") from e
    except Exception as e:
        app_logger.error(f"Unexpect error when executing msopgen: {e}")
        raise Exception("Unexpect error when executing msopgen: {e}") from e





def generate_operator_structure(project_id, ops_prototype_file):
    project = query_project_by_id(project_id)
    if not project:
        app_logger.error(f"Project with id {project_id} not found")
        raise InValidRequestException("Project with id {} not found".format(project_id))

    project_path = Path(project.project_path)

    op_class, op_name = _read_ops_prototype(ops_prototype_file)

    assistant_script = project_path / "scripts" / "assistant.py"

    if assistant_script.exists():
        return _execute_assistant_script(project_path, op_class, op_name)
    else:
        return _execute_msopgen(project_path, op_class, op_name, ops_prototype_file)
