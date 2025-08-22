import os
import unittest
import sqlite3
import json
import tempfile
from unittest.mock import patch, MagicMock
from msprobe.visualization.db_utils import to_db, node_to_db, config_to_db, get_graph_unique_id, get_node_unique_id
from msprobe.visualization.utils import GraphConst


class TestDatabaseUtils(unittest.TestCase):
    def setUp(self):
        self.db_file = tempfile.NamedTemporaryFile(delete=False)
        self.db_file.close()
        self.db_name = self.db_file.name

    def tearDown(self):
        if os.path.exists(self.db_name):
            os.unlink(self.db_name)

    def test_get_graph_unique_id(self):
        # 测试获取图的唯一标识符
        graph = MagicMock()
        graph.data_source = "source"
        graph.step = 1
        graph.rank = 0
        self.assertEqual(get_graph_unique_id(graph), "source10")

    def test_get_node_unique_id(self):
        # 测试获取节点的唯一标识符
        graph = MagicMock()
        graph.data_source = "source"
        graph.step = 1
        graph.rank = 0

        node = MagicMock()
        node.id = "node1"
        self.assertEqual(get_node_unique_id(graph, node), "source10node1")

    @patch('msprobe.core.common.log.logger')
    def test_to_db_single_record(self, mock_logger):
        # 测试单条数据插入
        create_table_sql = "CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)"
        insert_sql = "INSERT INTO test (id, name) VALUES (?, ?)"
        data = [(1, "test")]

        to_db(self.db_name, create_table_sql, insert_sql, data)

        # 验证数据是否插入
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test")
        result = cursor.fetchall()
        conn.close()

        self.assertEqual(result, [(1, "test")])
        mock_logger.error.assert_not_called()

    @patch('msprobe.core.common.log.logger')
    def test_to_db_multiple_records(self, mock_logger):
        # 测试多条数据插入
        create_table_sql = "CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)"
        insert_sql = "INSERT INTO test (id, name) VALUES (?, ?)"
        data = [(1, "test1"), (2, "test2"), (3, "test3")]

        to_db(self.db_name, create_table_sql, insert_sql, data, db_insert_size=2)

        # 验证数据是否插入
        conn = sqlite3.connect(self.db_name)
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM test")
        result = cursor.fetchall()
        conn.close()

        self.assertEqual(len(result), 3)
        mock_logger.error.assert_not_called()

    @patch('msprobe.core.common.log.logger.error')
    def test_to_db_sql_error(self, mock_logger):
        # 测试SQL错误处理
        create_table_sql = "CREATE TABLE test (id INTEGER PRIMARY KEY, name TEXT)"
        insert_sql = "INVALID SQL"  # 故意使用无效SQL
        data = [(1, "test")]

        with self.assertRaises(RuntimeError):
            to_db(self.db_name, create_table_sql, insert_sql, data)

        mock_logger.assert_called_once()

    @patch('msprobe.visualization.db_utils.to_db')
    @patch('msprobe.visualization.db_utils.get_graph_unique_id')
    @patch('msprobe.visualization.db_utils.get_node_unique_id')
    @patch('msprobe.visualization.builder.msprobe_adapter.format_node_data')
    def test_node_to_db(self, mock_format, mock_node_id, mock_graph_id, mock_to_db):
        # 测试节点数据插入数据库
        graph = MagicMock()
        graph.data_source = "source"
        graph.step = 1
        graph.rank = 0
        graph.data_path = "/path"

        node1 = MagicMock()
        node1.id = "node1"
        node1.op.value = "OP1"
        node1.upnode = None
        node1.data = {GraphConst.JSON_INDEX_KEY: 1, GraphConst.OVERFLOW_LEVEL: "LOW"}
        node1.micro_step_id = 1
        node1.matched_node_link = ["link1"]
        node1.stack_info = ["stack1"]
        node1.matched_distributed = ["dist1"]
        node1.input_data = {"input": "data"}
        node1.output_data = {"output": "data"}

        node2 = MagicMock()
        node2.id = "node2"
        node2.op.value = "OP2"
        node2.upnode = node1
        node2.data = {}
        node2.micro_step_id = None
        node2.matched_node_link = []
        node2.stack_info = []
        node2.matched_distributed = []
        node2.input_data = {}
        node2.output_data = {}

        graph.node_map = {"node1": node1, "node2": node2}

        mock_graph_id.return_value = "graph_id"
        mock_node_id.side_effect = ["node_id1", "node_id2", "node_id1", "node_id2"]
        mock_format.side_effect = [{"formatted": "input"}, {"formatted": "output"}]

        node_to_db(graph, self.db_name)

        # 验证to_db函数被正确调用
        expected_data = [
            (
                "node_id1", "graph_id", 0, "node1", "OP1", "", 1, "LOW", 1,
                json.dumps(["link1"]), json.dumps(["stack1"]), json.dumps(["dist1"]), 0,
                json.dumps({"input": "data"}), json.dumps({"output": "data"}),
                "source", "/path", 1, 0
            ),
            (
                "node_id2", "graph_id", 1, "node2", "OP2", "node_id2", None, None, 0,
                json.dumps([]), json.dumps([]), json.dumps([]), 0,
                json.dumps({}), json.dumps({}),
                "source", "/path", 1, 0
            )
        ]

        mock_to_db.assert_called_once()
        args, _ = mock_to_db.call_args
        self.assertEqual(args[0], self.db_name)
        self.assertIn("CREATE TABLE IF NOT EXISTS tb_nodes", args[1])
        self.assertIn("INSERT INTO tb_nodes", args[2])
        self.assertEqual(args[3], expected_data)

    @patch('msprobe.visualization.db_utils.to_db')
    def test_config_to_db(self, mock_to_db):
        # 测试配置数据插入数据库
        config = MagicMock()
        config.graph_b = None
        config.task = "task"
        config.tool_tip = "tooltip"
        config.micro_steps = 5
        config.overflow_check = 1
        config.node_colors = {"type1": "red"}

        config_to_db(config, self.db_name)

        # 验证to_db函数被正确调用
        expected_data = [
            (
                "1", "build", "task", "tooltip", 5, 1,
                json.dumps({"type1": "red"})
            )
        ]

        mock_to_db.assert_called_once()
        args, _ = mock_to_db.call_args
        self.assertEqual(args[0], self.db_name)
        self.assertIn("CREATE TABLE IF NOT EXISTS tb_config", args[1])
        self.assertIn("INSERT OR IGNORE INTO tb_config", args[2])
        self.assertEqual(args[3], expected_data)

    @patch('msprobe.visualization.db_utils.to_db')
    def test_config_to_db_compare(self, mock_to_db):
        # 测试比较模式下的配置数据插入
        config = MagicMock()
        config.graph_b = MagicMock()  # 存在graph_b，应使用compare模式
        config.task = "task"
        config.tool_tip = "tooltip"
        config.micro_steps = 5
        config.overflow_check = 1
        config.node_colors = {"type1": "red"}

        config_to_db(config, self.db_name)

        # 验证to_db函数被正确调用
        expected_data = [
            (
                "1", "compare", "task", "tooltip", 5, 1,
                json.dumps({"type1": "red"})
            )
        ]

        mock_to_db.assert_called_once()
        args, _ = mock_to_db.call_args
        self.assertEqual(args[3], expected_data)


if __name__ == '__main__':
    unittest.main()
