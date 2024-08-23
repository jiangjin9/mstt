import os

from unittest import TestCase
from unittest.mock import patch

from grad_tool.test.ut_ms.only_optimizer import main

import yaml
file_path = os.path.abspath(__file__)
directory = os.path.dirname(file_path)


def update_yaml_key_value(yaml_file, key, new_value):
    try:
        with open(yaml_file, 'r') as file:
            data = yaml.safe_load(file)

        if key in data:
            data[key] = new_value
            with open(yaml_file, 'w') as file:
                yaml.safe_dump(data, file, indent=4)
            print(f"键 '{key}' 的值已更新为 '{new_value}'。")
        else:
            print(f"键 '{key}' 在YAML文件中不存在。")
    except yaml.YAMLError as e:
        print(f"YAML解析错误: {e}")



class TestMsGradientMonitor(TestCase):
    def test_gradient_monitor(self):
        config_path = os.path.join(directory, "config.yaml")
        gradient_output_path = os.path.join(directory, "gradient_output")
        update_yaml_key_value(config_path, "output_path", gradient_output_path)
        main()
        update_yaml_key_value(config_path, "output_path", "")