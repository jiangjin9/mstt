import unittest
from unittest.mock import patch
from msprobe.pytorch.visualization.compare.graph_comparator import GraphComparator
from msprobe.pytorch.visualization.graph.graph import Graph
from msprobe.pytorch.visualization.graph.base_node import BaseNode
from msprobe.pytorch.visualization.graph.node_op import NodeOp
from msprobe.pytorch.visualization.utils import GraphConst


class TestGraphComparator(unittest.TestCase):

    def setUp(self):
        self.graphs = [Graph("model1"), Graph("model2")]
        self.data_paths = ["step1/rank/dump.json", "step2/rank/dump.json"]
        self.stack_path = "step1/rank/stack.json"
        self.output_path = "output/output.vis"

    @patch('msprobe.pytorch.visualization.compare.graph_comparator.get_compare_mode')
    @patch('msprobe.pytorch.visualization.compare.graph_comparator.load_json_file')
    @patch('msprobe.pytorch.visualization.compare.graph_comparator.load_data_json_file')
    def test__parse_param(self, mock_load_data_json_file, mock_load_json_file, mock_get_compare_mode):
        mock_load_data_json_file.return_value = "data_dict"
        mock_load_json_file.return_value = "construct_dict"
        mock_get_compare_mode.return_value = GraphConst.SUMMARY_COMPARE
        self.comparator = GraphComparator(self.graphs, self.data_paths, self.stack_path, self.output_path)
        self.comparator._parse_param(self.data_paths, self.stack_path, self.output_path)

        self.assertEqual(self.comparator.dump_path_param, {
            'npu_json_path': self.data_paths[0],
            'bench_json_path': self.data_paths[1],
            'stack_json_path': self.stack_path,
            'is_print_compare_log': True
        })
        self.assertEqual(self.comparator.output_path, self.output_path)
    
    @patch('msprobe.pytorch.visualization.compare.graph_comparator.get_compare_mode')
    @patch('msprobe.pytorch.visualization.compare.graph_comparator.load_json_file')
    @patch('msprobe.pytorch.visualization.compare.graph_comparator.load_data_json_file')
    def test_bad_precision_status(self, mock_load_data_json_file, mock_load_json_file, mock_get_compare_mode):
        mock_load_data_json_file.return_value = "data_dict"
        mock_load_json_file.return_value = "construct_dict"
        mock_get_compare_mode.return_value = GraphConst.SUMMARY_COMPARE
        node = BaseNode(NodeOp.function_api, 'test_api')
        self.comparator = GraphComparator(self.graphs, self.data_paths, self.stack_path, self.output_path)
        self.comparator.ma.add_error_key(node.get_output_data())
        node.add_suggestions()
        suggestions = node.get_suggestions()
        self.assertEqual(suggestions['text'], '此api精度比对结果疑似异常，请使用msprobe工具的预检功能对api进行精度检测')
