import os

from unittest import TestCase
from unittest.mock import patch

from grad_tool.test.ut_ms.only_optimizer import main

import yaml
file_path = os.path.abspath(__file__)
directory = os.path.dirname(file_path)


def save_dict_as_yaml(data, yaml_file_path):
    # 将字典保存为YAML文件
    with open(yaml_file_path, 'w') as yaml_file:
        yaml.dump(data, yaml_file, default_flow_style=False)
    print(f"字典已保存为YAML文件: {yaml_file_path}")





class TestMsGradientMonitor(TestCase):
    def test_gradient_monitor(self):
        config_path = os.path.join(directory, "config.yaml")
        gradient_output_path = os.path.join(directory, "gradient_output")
        config_dict = {
            "level": "L2",
            "param_list": None,
            "rank": None,
            "step": [1, 3],
            "bounds": None,
            "output_path": gradient_output_path,
        }
        save_dict_as_yaml(config_dict, config_path)

        main()