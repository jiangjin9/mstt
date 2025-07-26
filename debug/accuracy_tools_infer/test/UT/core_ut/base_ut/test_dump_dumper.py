import unittest
from unittest import mock

from msprobe.core.base import BaseDumper
from msprobe.utils.exceptions import MsprobeException


class DummyDumper(BaseDumper):
    def register_hook(self):
        pass


class DummyNode:
    def __init__(self, name):
        self.name = name


class TestBaseDumper(unittest.TestCase):

    def setUp(self):
        self.dumper = DummyDumper(data_mode="test")

    def test_through_nodes_with_string(self):
        nodes = ["input1", "input2"]
        data_map = {"input1": 123, "input2": 456}
        results = list(self.dumper.through_nodes(nodes, "nodeX", "input", data_map))
        self.assertEqual(results[0], ["nodeX", "input", "input1", 0, 123])
        self.assertEqual(results[1], ["nodeX", "input", "input2", 1, 456])

    def test_through_nodes_with_named_objects(self):
        nodes = [DummyNode("tensorA"), DummyNode("tensorB")]
        data_map = {"tensorA": "A_data", "tensorB": "B_data"}
        results = list(self.dumper.through_nodes(nodes, "MyNode", "output", data_map))
        self.assertEqual(results[0], ["MyNode", "output", "tensorA", 0, "A_data"])
        self.assertEqual(results[1], ["MyNode", "output", "tensorB", 1, "B_data"])

    def test_through_nodes_with_invalid_type(self):
        nodes = [123]  # Not a str and has no 'name'
        with self.assertRaises(MsprobeException):
            list(self.dumper.through_nodes(nodes, "BrokenNode", "input", {}))

    @mock.patch("msprobe.core.base.dump_dumper.release")
    def test_release_hook_calls_release(self, mock_release):
        self.dumper.handler = ["h1", "h2", "h3"]
        self.dumper.release_hook()
        self.assertEqual(mock_release.call_count, 3)
        mock_release.assert_any_call("h1")
        mock_release.assert_any_call("h2")
        mock_release.assert_any_call("h3")
