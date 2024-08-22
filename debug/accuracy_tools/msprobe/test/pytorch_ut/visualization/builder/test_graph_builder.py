import unittest
from unittest.mock import MagicMock, patch
from msprobe.pytorch.visualization.builder.graph_builder import GraphBuilder, Graph


class TestGraphBuilder(unittest.TestCase):

    def setUp(self):
        self.construct_path = "step/rank/construct.json"
        self.data_path = "step/rank/dump.json"
        self.model_name = "TestModel"
        self.graph = Graph(self.model_name)
        self.construct_dict = {
            "Tensor1": "Module1",
            "Module1": None
        }
        self.data_dict = {
            "Module1": {"data": "data for Module1"},
            "Tensor1": {"data": "data for Tensor1"}
        }

    @patch('msprobe.pytorch.visualization.builder.graph_builder.load_json_file')
    @patch('msprobe.pytorch.visualization.builder.graph_builder.load_data_json_file')
    def test_build(self, mock_load_data_json_file, mock_load_json_file):
        mock_load_data_json_file.return_value = self.data_dict
        mock_load_json_file.return_value = self.construct_dict

        graph = GraphBuilder.build(self.construct_path, self.data_path, self.model_name)
        self.assertIsNotNone(graph)
        self.assertIsInstance(graph, Graph)
        self.assertEqual(len(graph.node_map), 3)

    @patch('msprobe.pytorch.visualization.builder.graph_builder.save_json_file')
    def test_to_json(self, mock_save_json_file):
        GraphBuilder.to_json("step/rank/output.vis", self.graph)
        mock_save_json_file.assert_called_once()

    @patch('msprobe.pytorch.visualization.graph.node_op.NodeOp.get_node_op')
    @patch('msprobe.pytorch.visualization.builder.msprobe_adapter.get_input_output', return_value=([], []))
    def test__init_nodes(self, mock_get_input_output, mock_get_node_op):
        GraphBuilder._init_nodes(self.graph, self.construct_dict, self.data_dict)
        mock_get_node_op.assert_any_call("Tensor1")
        mock_get_node_op.assert_any_call("Module1")
        self.assertIs(self.graph.root, self.graph.get_node("TestModel"))

    def test__create_or_get_node(self):
        node_op = MagicMock()
        data_dict = {"node1": {}}
        node = GraphBuilder._create_or_get_node(self.graph, data_dict, node_op, "node1")
        self.assertIn("node1", self.graph.node_map)
        self.assertEqual(node.get_input_data(), {})
        self.assertEqual(node.get_output_data(), {})
