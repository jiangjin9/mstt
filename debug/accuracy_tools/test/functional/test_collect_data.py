import os
from unittest import TestCase
from unittest.mock import Mock, mock_open, patch
from atat.pytorch.functional.data_collector import build_collect_data
import atat.pytorch.functional.data_processor as data_processor
from atat.pytorch.functional.data_processor import \
    ModuleForwardInputsOutputs, ModuleBackwardInputsOutputs


# mock_file = Mock()
m = mock_open()


class TestDataCollector(TestCase):

    @patch.object(data_processor.DataProcessor, "analyze_element")
    def test_data_collector_should_call_3_times_analyze_element_when_forward(self, mock_analyze_element: Mock):
        config = Mock(task='summary', scope=['forward', 'backward'], api_list=['a'])
        self.data_collector = build_collect_data(config)

        mock_args, mock_kwargs, mock_output = Mock(), Mock(), Mock()
        module_input_output = ModuleForwardInputsOutputs(args=mock_args, kwargs=mock_kwargs, output=mock_output)
        name_template, module_type, module, pid = "forward", Mock(), Mock(), os.getpid()
        self.data_collector(name_template, module_type, module, pid, module_input_output)
        mock_analyze_element.assert_any_call((mock_args, ))
        mock_analyze_element.assert_any_call(mock_kwargs)
        mock_analyze_element.assert_any_call((mock_output, ))

    @patch.object(data_processor.DataProcessor, "analyze_element")
    def test_data_collector_should_call_twice_analyze_element_when_backward(self, mock_analyze_element: Mock):
        config = Mock(task='summary', scope=['backward'], api_list=[])
        self.data_collector = build_collect_data(config)

        grad_input, grad_output = Mock(), Mock()
        module_input_output = ModuleBackwardInputsOutputs(grad_input=grad_input, grad_output=grad_output)
        name_template, module_type, module, pid = "backward", Mock(), Mock(), os.getpid()
        self.data_collector(name_template, module_type, module, pid, module_input_output)
        mock_analyze_element.assert_any_call((grad_input, ))
        mock_analyze_element.assert_any_call((grad_output, ))
