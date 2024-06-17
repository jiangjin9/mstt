import os
from unittest import TestCase
from atat.pytorch.common import parse_json_info_forward_backward


class TestParseJsonIntoForwardAndBackward(TestCase):
    def test_forward_backward_module_real_data(self):
        current_file_path = __file__
        current_dir = os.path.dirname(current_file_path)
        dump_json_path = os.path.join(current_dir, '..', 'test_data',  'dump.json')
        forward, backward, real_data_path = parse_json_info_forward_backward(dump_json_path)
        expected_forward = {"Torch.matmul.0": {
                "input_args": [
                    {
                        "type": "torch.Tensor", "shape": [3, 5], "dtype": "torch.float32", "Max": 5.0,
                        "Min": -3.0, "Mean": 1.5, "Norm": 200, "requires_grad": True
                    },
                    {
                        "type": "torch.Tensor", "shape": [5, 3], "dtype": "torch.float32", "Max": 3.3,
                        "Min": -3.1, "Mean": 0.5, "Norm": 2020, "requires_grad": True
                    }
                ],
                "input_kwargs": {},
                "output": [
                    {
                        "type": "torch.Tensor", "shape": [3, 5], "dtype": "torch.float32", "Max": 3.3,
                        "Min": -3.1, "Mean": 0.5, "Norm": 202, "requires_grad": True
                    }
                ]
            }
        }
        self.assertEqual(forward, expected_forward)
        expected_backward = {"Torch.matmul.0": {
                "input_args": [{
                    "type": "torch.Tensor", "shape": [3, 5], "dtype": "torch.float32", "Max": 3.3,
                            "Min": -3.1, "Mean": 0.5, "Norm": 202, "requires_grad": True
                }],
                "output": [
                    {
                        "type": "torch.Tensor", "shape": [3, 5], "dtype": "torch.float32", "Max": 5.0,
                        "Min": -3.0, "Mean": 1.5, "Norm": 200, "requires_grad": True
                    },
                    {
                        "type": "torch.Tensor", "shape": [5, 3], "dtype": "torch.float32", "Max": 3.3,
                        "Min": -3.1, "Mean": 0.5, "Norm": 2020, "requires_grad": True
                    }
                ]
            }
        }
        self.assertEqual(backward, expected_backward)
        self.assertIsNone(real_data_path)
