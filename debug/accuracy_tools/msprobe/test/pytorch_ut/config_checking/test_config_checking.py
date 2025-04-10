import os
import random
import shutil
import unittest
import torch
import json
import numpy as np
import torch.nn as nn
from msprobe.pytorch.config_checking.config_checker import ConfigChecker
from msprobe.pytorch.config_checking.checkers.random_checker import apply_patches

testdir = os.path.dirname(__file__)
config_checking_dir = os.path.dirname(testdir)
temp_dir = os.path.join(config_checking_dir, "temp")
os.makedirs(temp_dir, exist_ok=True)


def seed_all(seed=1234, mode=False):
    random.seed(seed)
    os.environ['PYTHONHASHSEED'] = str(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(mode)


class MockModule(nn.Module):
    def __init__(self):
        super().__init__()
        self.linear = nn.Linear(10, 5)
        self.relu = nn.ReLU()

    def forward(self, x, y):
        x1 = self.linear(x)
        x2 = self.relu(x1)
        return x2


def get_test_dataset():
    inputs = [torch.rand(10, 10) for _ in range(10)]
    labels = [torch.randint(0, 5, (10,)) for _ in range(10)]
    return zip(inputs, labels)


def get_test_model():
    test_module = MockModule()
    nn.init.constant_(test_module.linear.weight, 1.0)
    nn.init.constant_(test_module.linear.bias, 1.0)
    return test_module


@unittest.mock.patch("msprobe.pytorch.config_checking.checkers.pip_checker.collect_pip_data")
@unittest.mock.patch("msprobe.pytorch.config_checking.checkers.env_args_checker.collect_env_data")
def train_test(config_dict, seed, mock_env, mock_pip):
    mock_env.return_value = {"HCCL_DETERMINISTIC": False}
    if seed == 1234:
        mock_pip.return_value = "transformers=0.0.1"
    else:
        mock_pip.return_value = "transformers=0.0.2"
    seed_all(seed)

    loss_fun = nn.CrossEntropyLoss()
    test_module = get_test_model()
    optimizer = torch.optim.SGD(test_module.parameters(), lr=1e-2)

    config_path = os.path.join(temp_dir, "config.json")
    json.dump(config_dict, open(config_path, 'w', encoding='utf-8'))
    ConfigChecker(config_path, test_module)

    try:
        for input_data, label in get_test_dataset():
            output = test_module(input_data, y=input_data)
            loss = loss_fun(output, label)
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()
    except Exception:
        pass


class TestConfigChecker(unittest.TestCase):
    def tearDown(self):
        shutil.rmtree(temp_dir)

    def test_all(self):
        config_dict1 = {
            "env args": True,
            "pip data": True,
            "shell path": [os.path.join(testdir, "cmp.sh")],
            "output zip path": os.path.join(temp_dir, "config_check_pack1.zip")
        }
        train_test(config_dict1, 1234)

        ConfigChecker.pre_forward_fun_list = []
        apply_patches()

        config_dict2 = {
            "env args": True,
            "pip data": True,
            "shell path": [os.path.join(testdir, "bench.sh")],
            "output zip path": os.path.join(temp_dir, "config_check_pack2.zip")
        }
        train_test(config_dict2, 1233)

        ConfigChecker.compare(config_dict1["output zip path"],
                              config_dict2["output zip path"],
                              os.path.join(temp_dir, "compare_output"))

        compare_output_dir = os.path.join(temp_dir, "compare_output", "output")
        with open(os.path.join(compare_output_dir, "pip_data_check_result.txt"), 'r', encoding='utf-8') as file:
            lines = file.readlines()
        with open(os.path.join(compare_output_dir, "hyperparameter_diff.txt"), 'r', encoding='utf-8') as file:
            hyperparameter_diff = file.readlines()
        self.assertEqual(lines[1], " package_name:transformers, npu_version:0.0.1, bench_version:0.0.2\n")
        self.assertEqual(len(hyperparameter_diff), 6)
        self.assertEqual(hyperparameter_diff[1],
                         '  Parameter \'load\' (matched with \'load\'): load: "./aaa" -> "your model ckpt path"\n')
        
        with open(os.path.join(compare_output_dir, "random_check_result.txt"), 'r', encoding='utf-8') as file:
            random_diff = json.load(file)
        random_result = {
            "rank0": {
                "torch.manual_seed": "[added]",
                "torch.rand": "[added]",
                "torch.randint": "[added]"
            }
        }
        self.assertEqual(random_diff, random_result)

        with open(os.path.join(compare_output_dir, "dataset_check_result.txt"), 'r', encoding='utf-8') as file:
            dataset_diff = json.load(file)
        dataset_result = {
            "rank0": {
                "args": {
                    "0": {
                        "max": "[changed]: 0.9874104261398315 -> 0.9969213008880615",
                        "min": "[changed]: 0.006492018699645996 -> 0.003865957260131836",
                        "mean": "[changed]: 0.483647882938385 -> 0.5209075212478638",
                        "norm": "[changed]: 5.576207637786865 -> 5.976160049438477"
                    }
                },
                "kwargs": {
                    "y": {
                        "max": "[changed]: 0.9874104261398315 -> 0.9969213008880615",
                        "min": "[changed]: 0.006492018699645996 -> 0.003865957260131836",
                        "mean": "[changed]: 0.483647882938385 -> 0.5209075212478638",
                        "norm": "[changed]: 5.576207637786865 -> 5.976160049438477"
                    }
                }
            }
        }
        self.assertEqual(dataset_diff, dataset_result)
        
