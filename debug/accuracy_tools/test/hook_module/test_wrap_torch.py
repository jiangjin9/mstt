from unittest import TestCase
from unittest.mock import Mock, patch, DEFAULT
import torch
from calibrator.hook_module.api_registry import api_register


def forward_pre_hook(module, args, kwargs):
    return args, kwargs


def forward_hook(module, args, kwargs, output):
    return output


def backward_hook(grad_input, grad_output):
    return grad_input


class TestInitializeHook(TestCase):
    # @patch.multiple('test_wrap_torch', forward_pre_hook=DEFAULT, forward_hook=DEFAULT, backward_hook=DEFAULT)
    def test_initialize_hook_should_call_hook(self):
        build_hook = Mock(return_value=(forward_pre_hook, forward_hook, backward_hook))
        api_register.initialize_hook(build_hook)
        api_register.api_modularity()

        x1 = torch.randn(10)
        x2 = torch.randn(20)
        y = torch.concat((x1, x2))
