import unittest
from msprobe.visualization.compare.multi_mapping import MultiMapping
from msprobe.visualization.graph.graph import Graph
from msprobe.visualization.graph.base_node import BaseNode
from msprobe.visualization.graph.node_op import NodeOp
from msprobe.visualization.utils import GraphConst


class TestMultiMapping(unittest.TestCase):

    def setUp(self):
        pass

    def test_validate_yaml(self):
        multi_mapping = MultiMapping.validate_yaml({})
        self.assertEqual(multi_mapping, {})

        multi_mapping = MultiMapping.validate_yaml([])
        self.assertEqual(multi_mapping, {})

        multi_mapping = MultiMapping.validate_yaml({'a': 'b'})
        self.assertEqual(multi_mapping, {('a',): ('b',)})

        multi_mapping = MultiMapping.validate_yaml({'a': 'b  c  d'})
        self.assertEqual(multi_mapping, {('a',): ('b  c  d',)})

        multi_mapping = MultiMapping.validate_yaml({'a': 'b, c, d'})
        self.assertEqual(multi_mapping, {('a',): ('b', 'd')})

    def test_validate_ids_in_graph(self):
        graph = Graph("model_name")
        graph.node_map = {'node1': BaseNode(NodeOp.module, 'node1'),
                          'node2': BaseNode(NodeOp.module, 'node2'),
                          'node3': BaseNode(NodeOp.module, 'node3')}
        result = MultiMapping.validate_ids_in_graph(['node1', 'node3'], graph)
        self.assertTrue(result)

        result = MultiMapping.validate_ids_in_graph(['node1', 'node5'], graph)
        self.assertFalse(result)

    def test_get_merged_nodes_data(self):
        node_ids = ['Module.layer1.Linear.forward.0', 'Module.layer3.Linear.forward.0']
        dump_data = {'Module.layer1.Linear.forward.0': {'input_args': [
            {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [100, 10], 'Max': 3.029174327850342,
             'Min': -3.405808448791504, 'Mean': -0.08760099112987518, 'Norm': 31.511741638183594,
             'requires_grad': False}], 'input_kwargs': {}, 'output': [
            {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [100, 20], 'Max': 2.280996561050415,
             'Min': -2.6040544509887695, 'Mean': -0.05008987337350845, 'Norm': 26.9143123626709,
             'requires_grad': True}], 'parameters': {
            'weight': {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [20, 10], 'Max': 0.31333038210868835,
                       'Min': -0.3147874176502228, 'Mean': -0.007642852142453194, 'Norm': 2.594407558441162,
                       'requires_grad': True},
            'bias': {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [20], 'Max': 0.3160688579082489,
                     'Min': -0.31076428294181824, 'Mean': -0.05035770684480667, 'Norm': 0.8817608952522278,
                     'requires_grad': True}}, 'is_recompute': False},
            'Module.layer3.Linear.forward.0': {'input_args': [
                {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [100, 30], 'Max': 1.8936877250671387,
                 'Min': -1.60052490234375, 'Mean': -0.05550510436296463, 'Norm': 21.1639404296875,
                 'requires_grad': True}], 'input_kwargs': {}, 'output': [
                {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [100, 1], 'Max': 0.8175169229507446,
                 'Min': -0.3781408369541168, 'Mean': 0.16728776693344116, 'Norm': 2.627354145050049,
                 'requires_grad': True}], 'parameters': {
                'weight': {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [1, 30],
                           'Max': 0.17745383083820343, 'Min': -0.11874081194400787, 'Mean': 0.013812449760735035,
                           'Norm': 0.48705562949180603, 'requires_grad': True},
                'bias': {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [1], 'Max': 0.1430283486843109,
                         'Min': 0.1430283486843109, 'Mean': 0.1430283486843109, 'Norm': 0.1430283486843109,
                         'requires_grad': True}}, 'is_recompute': False}}
        multi_node_data = {'input_args': [
            {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [100, 10], 'Max': 3.029174327850342,
             'Min': -3.405808448791504, 'Mean': -0.08760099112987518, 'Norm': 31.511741638183594,
             'requires_grad': False}], 'input_kwargs': {}, 'output': [
            {'type': 'torch.Tensor', 'dtype': 'torch.float32', 'shape': [100, 1], 'Max': 0.8175169229507446,
             'Min': -0.3781408369541168, 'Mean': 0.16728776693344116, 'Norm': 2.627354145050049,
             'requires_grad': True}]}
        result = MultiMapping.get_merged_nodes_data(node_ids, dump_data, 'multi_node0')
        self.assertEqual(result, {'multi_node0': multi_node_data})
        result = MultiMapping.get_merged_nodes_data([], dump_data, 'multi_node0')
        self.assertEqual(result, {})

    def test_merge_nodes(self):
        graph = Graph('graph')
        graph.add_node(NodeOp.module, 'Module.layer1.Linear.forward.0', graph.root)
        graph.add_node(NodeOp.module, 'Module.layer2.Linear.forward.0', graph.root)
        graph.add_node(NodeOp.module, 'Module.layer3.Linear.forward.0', graph.root)
        result = MultiMapping.merge_nodes(['Module.layer1.Linear.forward.0', 'Module.layer3.Linear.forward.0'],
                                          graph)
        self.assertTrue(isinstance(result.multi_node, BaseNode))
        self.assertEqual(result.multi_node.subnodes, [graph.get_node('Module.layer1.Linear.forward.0'),
                                           graph.get_node('Module.layer2.Linear.forward.0'),
                                           graph.get_node('Module.layer3.Linear.forward.0')])
        self.assertEqual(result.multi_node.upnode, graph.get_node('graph'))
        self.assertEqual(result.multi_node.id, GraphConst.MERGE_NODES + '.forward.0')

        result = MultiMapping.merge_nodes(['Module.layer1.Linear.forward.0'], graph)
        self.assertEqual(result.multi_node, graph.get_node('Module.layer1.Linear.forward.0'))

        result = MultiMapping.merge_nodes(['Module.layer5.Linear.forward.0', 'Module.layer6.Linear.forward.0'],
                                          graph)
        self.assertIsNone(result.multi_node)

        result = MultiMapping.merge_nodes(['Module.layer3.Linear.forward.0', 'Module.layer1.Linear.forward.0'],
                                          graph)
        self.assertIsNone(result.multi_node)

    def test_split_mapping_str(self):
        result = MultiMapping._split_mapping_str('a, b,c, d')
        self.assertEqual(result, ('a', 'd'))

        result = MultiMapping._split_mapping_str('a')
        self.assertEqual(result, ('a',))

        result = MultiMapping._split_mapping_str('a b* c ')
        self.assertEqual(result, ('a b* c',))
