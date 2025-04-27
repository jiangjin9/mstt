import os
import random
import shutil
import unittest
import torch
import json
import numpy as np
import torch.nn as nn
from msprobe.pytorch.config_checking.config_checker import ConfigChecker
from msprobe.pytorch.config_checking.checkers.pip_checker import PipPackageChecker
from msprobe.pytorch.config_checking.checkers.random_checker import RandomChecker
from msprobe.pytorch.config_checking.checkers.dataset_checker import DatasetChecker
from msprobe.pytorch.config_checking.checkers.weights_checker import WeightsChecker
from msprobe.pytorch.config_checking.checkers.random_checker import apply_patches
from msprobe.core.common.file_utils import read_xlsx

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
def train_test(seed, output_zip_path, shell_path, mock_env, mock_pip):
    if seed == 1234:
        mock_pip.return_value = "transformers=0.0.1"
        mock_env.return_value = {"NCCL_DETERMINISTIC": True}
    else:
        mock_pip.return_value = "transformers=0.0.2"
        mock_env.return_value = {"HCCL_DETERMINISTIC": False, "ASCEND_LAUNCH_BLOCKING": 1}
    seed_all(seed)

    loss_fun = nn.CrossEntropyLoss()
    test_module = get_test_model()
    optimizer = torch.optim.SGD(test_module.parameters(), lr=1e-2)

    ConfigChecker(test_module, shell_path, output_zip_path)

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
        train_test(1234, os.path.join(temp_dir, "config_check_pack1.zip"), [os.path.join(testdir, "cmp.sh")])

        ConfigChecker.pre_forward_fun_list = []
        ConfigChecker.step = 0
        RandomChecker.write_once = False
        apply_patches()

        train_test(1233, os.path.join(temp_dir, "config_check_pack2.zip"), [os.path.join(testdir, "bench.sh")])

        ConfigChecker.compare(os.path.join(temp_dir, "config_check_pack1.zip"),
                              os.path.join(temp_dir, "config_check_pack2.zip"),
                              os.path.join(temp_dir, "compare_output"))

        compare_output_dir = os.path.join(temp_dir, "compare_output")


        total_check_result = read_xlsx(os.path.join(compare_output_dir, ConfigChecker.result_filename))
        self.assertEqual(total_check_result.columns.tolist(), ConfigChecker.result_header)
        target_total_check_result = [
            ['env', False],
            ['pip', False], 
            ['dataset', False], 
            ['weights', False], 
            ['hyperparameters', False],
            ['random', False]
            ]
        self.assertEqual(total_check_result.values.tolist(), target_total_check_result)

        pip_data_check_result = read_xlsx(os.path.join(compare_output_dir, ConfigChecker.result_filename), sheet_name=PipPackageChecker.target_name_in_zip)
        self.assertEqual(pip_data_check_result.columns.tolist(), PipPackageChecker.result_header)
        self.assertEqual(pip_data_check_result.iloc[0].tolist(), ['transformers', '0.0.1', '0.0.2', 'error'])

        random_check_result = read_xlsx(os.path.join(compare_output_dir, ConfigChecker.result_filename), sheet_name=RandomChecker.target_name_in_zip)
        self.assertEqual(random_check_result.columns.tolist(), RandomChecker.result_header)
        self.assertEqual(len(random_check_result), 3)

        dataset_check_result = read_xlsx(os.path.join(compare_output_dir, ConfigChecker.result_filename), sheet_name=DatasetChecker.target_name_in_zip)
        self.assertEqual(dataset_check_result.columns.tolist(), DatasetChecker.result_header)
        self.assertEqual(len(dataset_check_result), 20)

        weight_check_result = read_xlsx(os.path.join(compare_output_dir, ConfigChecker.result_filename), sheet_name=WeightsChecker.target_name_in_zip)
        self.assertEqual(weight_check_result.columns.tolist(), WeightsChecker.result_header)
        self.assertEqual(len(weight_check_result), 20)

