from unittest import TestCase
import torch
from atat.pytorch.common import recursive_apply_transform


class TestRecursiveApplyTransform(TestCase):
    def setUp(self) -> None:
        def transform(x, stack=None):
            return x ** 2

        self.transform = transform
        self.index = 0
        self.nested_data = {"a": [0, 1], "b": (2, 3)}
        self.expected_recursive_stack = [["a", "0"], ["a", "1"], ["b", "0"], ["b", "1"]]
        self.expected_data_item = [0, 1, 2, 3]

    def check_transform_inputs(self, x, stack):
        self.assertEqual(x, self.expected_data_item[self.index])
        self.assertEqual(stack, self.expected_recursive_stack[self.index])
        self.index += 1

    def testRecursiveStack(self):
        recursive_apply_transform(self.nested_data, self.check_transform_inputs)

    def testElement(self):
        arg = torch.tensor(3)
        self.assertEqual(recursive_apply_transform(arg, self.transform), torch.tensor(9))

    def testTupleAndList(self):
        arg = (torch.tensor(1), torch.tensor(4))
        self.assertEqual(recursive_apply_transform(arg, self.transform), (torch.tensor(1), torch.tensor(16)))

        arg = [torch.tensor(1), torch.tensor(4)]
        self.assertEqual(recursive_apply_transform(arg, self.transform), [torch.tensor(1), torch.tensor(16)])

    def testDict(self):
        arg = {"a": torch.tensor(4), "b": torch.tensor(10)}
        self.assertEqual(recursive_apply_transform(arg, self.transform), {"a": torch.tensor(16), "b": torch.tensor(100)})

