from unittest import TestCase
from unittest.mock import patch, MagicMock, Mock

from atat.pytorch.hook_module.hook_module import HOOKModule

class TestHookModule(TestCase):
    def test_init(self):
        def forward_pre_hook():
            pass
        def forward_hook():
            pass
        def backward_hook():
            pass

        def hook(prefix):
            return forward_pre_hook, forward_hook, backward_hook

        HOOKModule.prefix_op_name_ = "123"
        with (patch("atat.pytorch.hook_module.hook_module.hasattr", return_value=True)):
            test = HOOKModule(hook)
            #print(test._forward_pre_hooks.values())
            self.assertIn(forward_pre_hook, test._forward_pre_hooks.values())
            self.assertIn(forward_hook, test._forward_hooks.values())
            self.assertIn(backward_hook, test._backward_hooks.values())


    def test_call(self):
        def forward_pre_hook():
            return "result_input", "result_kwargs"
        def forward_hook():
            return 2
        def backward_hook():
            pass

        def hook(prefix):
            return forward_pre_hook, forward_hook, backward_hook
        HOOKModule.prefix_op_name_ = "123"
        test = HOOKModule(hook)
        test._call_func = Mock(return_value=1)
        result = test()
        self.assertEqual(result, 1)

    def test_call(self):
        def forward_pre_hook(self, input, kwargs):
            return input, kwargs
        def forward_hook(self, input, kwargs, result):
            return 2
        def backward_hook():
            pass

        def hook(prefix):
            return forward_pre_hook, forward_hook, backward_hook
        HOOKModule.prefix_op_name_ = "123"
        test = HOOKModule(hook)
        test.forward = Mock(return_value=1)
        result = test()
        print(result)
        self.assertEqual(result, 2)

