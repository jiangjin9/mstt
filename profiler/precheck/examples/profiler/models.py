import logging
from typing import Dict, Any, Tuple

import torch
import torch.nn as nn
from torch.utils.data import Dataset

logger = logging.getLogger(__name__)


# ============= Models =============
class SimpleResNet(nn.Module):
    def __init__(self, num_classes: int = 10):
        super().__init__()
        self.conv1 = nn.Conv2d(3, 64, kernel_size=7, stride=2, padding=3)
        self.bn1 = nn.BatchNorm2d(64)
        self.relu = nn.ReLU(inplace=True)
        self.maxpool = nn.MaxPool2d(kernel_size=3, stride=2, padding=1)
        self.fc = nn.Linear(64 * 56 * 56, num_classes)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.conv1(x)
        x = self.bn1(x)
        x = self.relu(x)
        x = self.maxpool(x)
        x = torch.flatten(x, 1)
        x = self.fc(x)
        return x


# ============= Datasets =============
class DummyImageDataset(Dataset):
    def __init__(self, input_shape: Tuple[int, ...], num_samples: int = 100):
        self.input_shape = input_shape
        self.num_samples = num_samples

    def __len__(self) -> int:
        return self.num_samples

    def __getitem__(self, idx: int) -> Tuple[torch.Tensor, torch.Tensor]:
        x = torch.randn(self.input_shape)
        y = torch.randint(0, 10, ())
        return x, y


# ============= Example Registry =============
class ExampleRegistry:
    @staticmethod
    def get_example_config(example_name: str) -> Dict[str, Any]:
        configs = {
            "resnet": {
                "model_class": SimpleResNet,
                "model_args": {"num_classes": 10},
                "dataset_class": DummyImageDataset,
                "dataset_args": {"input_shape": (3, 224, 224), "num_samples": 800},
                "batch_size": 8,
            },
        }

        if example_name not in configs:
            available_models = ", ".join(configs.keys())
            raise ValueError(
                f"Unknown example name: {example_name}. "
                f"Available models are: {available_models}"
            )

        return configs[example_name]
