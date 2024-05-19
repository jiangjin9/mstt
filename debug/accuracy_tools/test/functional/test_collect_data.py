import os
from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, mock_open, patch, DEFAULT
from calibrator.functional.data_collector import build_collect_data
import calibrator.functional.data_processor as data_processor
from calibrator.functional.data_processor import \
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

    # def test


# class TestDataWriter(TestCase):
    # @patch('calibrator.functional.data_collector.open', m)
    # @patch("json.dump")
    # def test_data_writer_initialize_json_file(self, mock_write):
    #     dump_file_path, stack_file_path, construct_file_path, dump_data_dir = Mock(), Mock(), Mock(), Mock()
    #     data_writer = DataWriter()
    #     data_writer.update_dump_paths(dump_file_path, stack_file_path, construct_file_path, dump_data_dir)
    #     task, level = Mock(), Mock()
    #     with patch('os.path.exists', Mock(return_value=False)):
    #         with patch.multiple(Path, touch=DEFAULT, __init__=DEFAULT) as mock_touch:
    #             data_writer.initialize_json_file(task=task, level=level)
    #             m.assert_called_once_with(dump_file_path, 'w')
        # m().assert_called_once()
        # m().assert_called_once_with({
        #     'task': task, 'level': level, 'dump_data_dir': dump_data_dir, 'data': {}
        # }, mock_file)


# class TestDataCollector(TestCase):
#     def test_data_collector_