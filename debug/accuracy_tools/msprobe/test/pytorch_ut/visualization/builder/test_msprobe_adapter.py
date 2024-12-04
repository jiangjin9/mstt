import unittest
from unittest.mock import patch
from msprobe.pytorch.visualization.builder.msprobe_adapter import (
    get_compare_mode,
    run_real_data,
    get_input_output,
    compare_data,
    format_node_data,
    compare_node,
    _format_decimal_string,
    _format_data
)
from msprobe.pytorch.visualization.utils import GraphConst


class TestMsprobeAdapter(unittest.TestCase):
    @patch('msprobe.pytorch.visualization.builder.msprobe_adapter.task_dumppath_get', return_value=(True, False))
    def test_get_compare_mode_summary(self, mock_task_dumppath_get):
        mode = get_compare_mode("dummy_param")
        self.assertEqual(mode, GraphConst.SUMMARY_COMPARE)

    @patch('msprobe.pytorch.visualization.builder.msprobe_adapter._do_multi_process')
    def test_run_real_data(self, mock_do_multi_process):
        run_real_data("dump_path", "csv_path")
        mock_do_multi_process.assert_called_once_with("dump_path", "csv_path")

    def test_get_input_output(self):
        node_data = {
            'input_args': [{'type': 'torch.Tensor', 'dtype': 'torch.int64', 'shape': [5],
                            'Max': 2049.0, 'Min': 0.0, 'Mean': 410.20001220703125, 'Norm': 2049.0009765625,
                            'requires_grad': False, 'full_op_name': 'Distributed.broadcast.0.forward_input.0'},
                           {'type': 'int', 'value': 0}],
            'input_kwargs': {'group': None},
            'output': [{'type': 'torch.Tensor', 'dtype': 'torch.int64', 'shape': [5],
                        'Max': 2049.0, 'Min': 0.0, 'Mean': 410.20001220703125, 'Norm': 2049.0009765625,
                        'requires_grad': False, 'full_op_name': 'Distributed.broadcast.0.forward_output.0'},
                       {'type': 'int', 'value': 0}, None]
        }
        node_id = "Distributed.broadcast.0.forward"
        input_data, output_data = get_input_output(node_data, node_id)
        self.assertIn("Distributed.broadcast.0.forward_output.0", output_data)
        self.assertIn("Distributed.broadcast.0.forward_input.0", input_data)

    def test_compare_data(self):
        data_dict_list1 = {'key1': {'type': 'Type1', 'dtype': 'DType1', 'shape': 'Shape1'}}
        data_dict_list2 = {'key1': {'type': 'Type1', 'dtype': 'DType1', 'shape': 'Shape1'}}
        self.assertTrue(compare_data(data_dict_list1, data_dict_list2))

    def test_format_node_data(self):
        data_dict = {'node1': {'data_name': 'data1', 'full_op_name': 'op1'}}
        result = format_node_data(data_dict)
        self.assertNotIn('data_name', result['node1'])
        self.assertNotIn('requires_grad', result['node1'])

    @patch('msprobe.pytorch.visualization.builder.msprobe_adapter.get_accuracy')
    def test_compare_node(self, mock_get_accuracy):
        node_ids = ["node1", "node2"]
        data_dicts = [{'node1': {"input_args": [], "input_kwargs": {}, "output": {}}},
                      {'node2': {"input_args": [], "input_kwargs": {}, "output": {}}}]
        stack_json_data = {}
        result = compare_node(node_ids, data_dicts, stack_json_data, False, False)
        mock_get_accuracy.assert_called_once()
        self.assertIsInstance(result, list)

    def test__format_decimal_string(self):
        s = "0.123456789%"
        formatted_s = _format_decimal_string(s)
        self.assertIn("0.123457%", formatted_s)

    def test__format_data(self):
        data_dict = {'value': 0.123456789}
        _format_data(data_dict)
        self.assertEqual(data_dict['value'], '0.123457')