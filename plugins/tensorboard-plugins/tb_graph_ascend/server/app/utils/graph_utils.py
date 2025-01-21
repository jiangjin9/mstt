import json
import os
from tensorboard.util import tb_logging
from .global_state import get_global_value, set_global_value

logger = tb_logging.get_logger()


class GraphUtils:

    # 检查是否使用缓存
    @staticmethod
    def check_jsondata(tag):
        _current_tag = get_global_value('current_tag')
        if _current_tag == tag:
            return get_global_value('current_file_data')
        else:
            return None

    # 读取json文件
    @staticmethod
    def get_jsondata(run, tag):
        json_data = None
        error_message = None
        logdir = get_global_value('logdir')
        if run is None or tag is None:
            error_message = 'The query parameters "run" and "tag" are required'
            return json_data, error_message
        run_dir = os.path.join(logdir, run)
        file_path = GraphUtils._load_json_file(run_dir, tag)
        json_data = GraphUtils._read_json_file(file_path)
        set_global_value('current_file_data', json_data)
        set_global_value('current_tag', tag)
        if json_data is None:
            error_message = f'vis file for tag "{tag}" not found in run "{run}"'
        return json_data, error_message

    @staticmethod
    def _load_json_file(run_dir, tag):
        """Load a single .vis file from a given directory based on the tag."""
        file_path = os.path.join(run_dir, f"{tag}.vis")
        if os.path.exists(file_path):
            # Store the path of the current file instead of loading it into memory
            set_global_value('current_file_path', tag)
            return file_path
        return None

    @staticmethod
    def _read_json_file(file_path):
        """Read and parse a JSON file from disk."""
        if file_path and os.path.exists(file_path):
            with open(file_path, 'r', encoding='utf-8') as f:
                try:
                    return json.load(f)
                except Exception as e:
                    logger.error(f'Error: the vis file "{file_path}" is not a legal JSON file!')
        else:
            logger.error(f'Error: the vis file "{file_path}" is not a legal JSON file!')
        return None
