import unittest
from unittest.mock import MagicMock
from msprobe.core.data_dump.scope import ModuleRangeScope
from msprobe.core.common.const import Const
from msprobe.mindspore.cell_processor import CellProcessor


class TestCellProcessor(unittest.TestCase):

    def setUp(self):
        self.scope_mock = MagicMock(spec=ModuleRangeScope)
        self.processor = CellProcessor(self.scope_mock)

    def test_init_with_scope(self):
        self.assertEqual(self.processor.scope, self.scope_mock)

    def test_init_without_scope(self):
        processor = CellProcessor(None)
        self.assertIsNone(processor.scope)

    def test_set_cell_count_new_cell(self):
        CellProcessor.cell_count = {} 
        result = CellProcessor.set_cell_count("cell_1")
        self.assertEqual(result, 0)
        self.assertEqual(CellProcessor.cell_count["cell_1"], 0)

    def test_set_cell_count_existing_cell(self):
        CellProcessor.cell_count = {"cell_1": 2}
        result = CellProcessor.set_cell_count("cell_1")
        self.assertEqual(result, 3)
        self.assertEqual(CellProcessor.cell_count["cell_1"], 3)

    def test_reset_cell_stats(self):
        CellProcessor.cell_count = {"cell_1": 1}
        CellProcessor.cell_stack = ["cell_1"]
        CellProcessor.api_parent_node = "node_1"
        CellProcessor.module_node = {"node_1": "parent_node"}
        
        CellProcessor.reset_cell_stats()

        self.assertEqual(CellProcessor.cell_count, {})
        self.assertEqual(CellProcessor.cell_stack, [])
        self.assertEqual(CellProcessor.api_parent_node, "")
        self.assertEqual(CellProcessor.module_node, {})

    def test_node_hook_begin_hook(self):
        CellProcessor.cell_count = {}
        CellProcessor.cell_stack = []
        name_prefix = "test_cell"
        begin_hook = self.processor.node_hook(name_prefix, Const.START)

        cell_mock = MagicMock()
        cell_mock.mindstudio_reserved_name = ""
        input_mock = MagicMock()

        begin_hook(cell_mock, input_mock)

        self.assertEqual(cell_mock.mindstudio_reserved_name, "test_cell" + Const.SEP + "0")
        self.assertEqual(CellProcessor.cell_stack, ["test_cell" + Const.SEP + "0"])
        self.assertEqual(CellProcessor.api_parent_node, "test_cell" + Const.SEP + "0")
        self.scope_mock.begin_module.assert_called_once_with("test_cell" + Const.SEP + "0")

    def test_node_hook_end_hook(self):
        CellProcessor.cell_count = {}
        CellProcessor.cell_stack = []
        name_prefix = "test_cell"
        begin_hook = self.processor.node_hook(name_prefix, Const.START)
        end_hook = self.processor.node_hook(name_prefix, Const.STOP)

        cell_mock = MagicMock()
        cell_mock.mindstudio_reserved_name = ""
        input_mock = MagicMock()
        output_mock = MagicMock()

        begin_hook(cell_mock, input_mock)
        
        end_hook(cell_mock, input_mock, output_mock)

        self.assertEqual(CellProcessor.cell_stack, [])
        self.assertIsNone(CellProcessor.api_parent_node)
        self.scope_mock.end_module.assert_called_once_with("test_cell" + Const.SEP + "0")
