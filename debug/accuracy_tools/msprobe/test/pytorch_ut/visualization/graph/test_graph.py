import unittest
from msprobe.pytorch.visualization.graph.graph import Graph, NodeOp
from msprobe.pytorch.visualization.graph.base_node import BaseNode
from msprobe.pytorch.visualization.utils import GraphConst


class TestGraph(unittest.TestCase):

    def setUp(self):
        self.graph = Graph("model_name")
        self.node_id = "node_id"
        self.node_op = NodeOp.module

    def test_add_node_and_get_node(self):
        self.graph.add_node(self.node_op, self.node_id)
        node = self.graph.get_node(self.node_id)
        self.assertIsNotNone(node)
        self.assertIn(self.node_id, self.graph.node_map)

    def test_to_dict(self):
        self.graph.add_node(self.node_op, self.node_id)
        result = self.graph.to_dict()
        self.assertEqual(result[GraphConst.JSON_ROOT_KEY], "model_name")
        self.assertIn(self.node_id, result[GraphConst.JSON_NODE_KEY])

    def test_str(self):
        self.graph.add_node(self.node_op, self.node_id)
        expected_str = f'{self.node_id}'
        self.assertIn(expected_str, str(self.graph))

    def test_match(self):
        graph_a = Graph("model_name_a")
        graph_b = Graph("model_name_b")
        node_a = BaseNode(self.node_op, self.node_id)
        graph_a.add_node(NodeOp.module, "node_id_a")
        graph_b.add_node(NodeOp.module, "node_id_b")
        matched_node, ancestors = Graph.match(graph_a, node_a, graph_b)
        self.assertIsNone(matched_node)
        self.assertEqual(ancestors, [])

    def test_dfs(self):
        graph = Graph("model_name")
        graph.add_node(NodeOp.module, "node_a")
        graph.add_node(NodeOp.module, "node_b")
        node_a = BaseNode(self.node_op, self.node_id)
        result = {}
        graph.dfs(node_a, result)
        self.assertEqual(result, {'node_id': {'id': 'node_id', 'node_type': 0, 'data': [{}],
                                              'output_data': [{}], 'input_data': [{}], 'upnode': 'None', 'subnodes': [],
                                              'matched_node_link': [], 'suggestions': [{}]}})
