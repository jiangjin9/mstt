import os
import re
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import pandas as pd
from msprobe.pytorch.monitor.csv2db import (
    CSV_FILE_PATTERN,
    CSV2DBConfig,
    MonitorDB,
    all_data_type_list,
    check_data_type_list,
    check_process_num,
    csv2db,
    pre_scan_single_rank,
    process_single_rank,
)


class TestCSV2DB(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.temp_dir, "test.db")
        self.config = CSV2DBConfig(
            monitor_path=self.temp_dir,
            process_num=2,
            data_type_list=["actv", "actv_grad"],
            step_partition=100
        )
        # 创建模拟的CSV目录结构
        self.rank_dir = os.path.join(self.temp_dir, "rank_0")
        os.makedirs(self.rank_dir)
        with open(os.path.join(self.rank_dir, "actv_100-200.csv"), "w") as f:
            f.write(
                "name,vpp_stage,micro_step,step,mean,max\n"
                "op1,1,0,100,0.5,1.0\n"
                "op2,1,0,100,0.3,0.8\n"
            )
        with open(os.path.join(self.rank_dir, "grad_300-400.csv"), "w") as f:
            f.write(
                "name,vpp_stage,micro_step,step,min,max\n"
                "op2,2,1,300,0.1,0.9\n"
            )
        with open(os.path.join(self.rank_dir, "actv_500-600.csv"), "w") as f:
            f.write(
                "name,vpp_stage,micro_step,step,mean,max\n"
                "op3,1,0,500,0.2,0.7\n"
            )
        # 创建第二个rank的目录
        self.rank_dir1 = os.path.join(self.temp_dir, "rank_1")
        os.makedirs(self.rank_dir1)
        with open(os.path.join(self.rank_dir1, "actv_100-200.csv"), "w") as f:
            f.write(
                "name,vpp_stage,micro_step,step,mean,max\n"
                "op1,1,0,100,0.6,1.1\n"
            )

    def tearDown(self):
        shutil.rmtree(self.temp_dir)

    def test_check_process_num_edge_cases(self):
        """测试边界进程数"""
        with self.assertRaises(ValueError):
            check_process_num(0)  # 0进程
        with self.assertRaises(ValueError):
            check_process_num(-1)  # 负数进程
        with self.assertRaises(ValueError):
            check_process_num(129)  # 超过最大限制(128)
        # 边界有效值
        check_process_num(1)  # 最小值
        check_process_num(128)  # 最大值

    def test_check_data_type_list_edge_cases(self):
        """测试数据类型边界情况"""
        # None使用默认值
        check_data_type_list(None)
        # 空列表
        check_data_type_list([])
        # 所有支持的类型
        check_data_type_list(all_data_type_list)
        # 混合有效和无效类型
        with self.assertRaises(ValueError):
            check_data_type_list(["actv", "invalid_type"])
        # 非列表输入
        with self.assertRaises(ValueError):
            check_data_type_list("actv")

    @patch("msprobe.pytorch.monitor.csv2db.read_csv")
    def test_pre_scan_with_empty_file(self, mock_read_csv):
        """测试空文件处理"""
        mock_read_csv.return_value = pd.DataFrame()  # 空DataFrame

        files = [os.path.join(self.rank_dir, "actv_100-200.csv")]
        result = pre_scan_single_rank(0, files)

        self.assertEqual(result["metrics"], {"actv"})
        self.assertEqual(result["targets"], [])

    @patch("msprobe.pytorch.monitor.csv2db.read_csv")
    def test_pre_scan_multiple_targets(self, mock_read_csv):
        """测试扫描多个目标"""
        mock_read_csv.return_value = pd.DataFrame({
            "name": ["op1", "op2"],
            "vpp_stage": [1, 2],
            "micro_step": [0, 1],
            "step": [100, 100],
            "mean": [0.5, 0.3],
            "max": [1.0, 0.8]
        })

        files = [os.path.join(self.rank_dir, "actv_100-200.csv")]
        result = pre_scan_single_rank(0, files)

        self.assertEqual(len(result["targets"]), 2)
        self.assertIn((1, "op1", 0), result["targets"])
        self.assertIn((2, "op2", 1), result["targets"])

    # 数据库操作测试
    def test_table_creation_logic(self):
        """测试表创建逻辑"""
        # _init_schema
        db = MonitorDB(self.db_path, 100)

        # 验证初始表结构
        tables = db.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'").fetchall()
        table_names = {t[0] for t in tables}
        expected_tables = {
            "monitoring_targets", "monitoring_metrics",
            "metric_stats", "global_stats"
        }
        self.assertTrue(expected_tables.issubset(table_names))

        # 验证全局统计初始值
        global_stats = db.conn.execute("SELECT * FROM global_stats").fetchall()
        self.assertEqual(len(global_stats), 4)

        db.conn.close()

    def test_metric_table_partitioning(self):
        """测试指标表的分区逻辑"""
        db = MonitorDB(self.db_path, 100)

        # 模拟需要创建多个分区的情况
        db._create_metric_table(1, 0, ["mean", "max"])  # step 0-99
        db._create_metric_table(1, 100, ["mean", "max"])  # step 100-199
        db._create_metric_table(1, 200, ["mean", "max"])  # step 200-299

        # 验证表是否创建创建
        self.assertTrue(db._table_exists("metric_1_step_0_99"))
        self.assertTrue(db._table_exists("metric_1_step_100_199"))
        self.assertTrue(db._table_exists("metric_1_step_200_299"))

        # 验证表结构
        columns = db.conn.execute(
            "PRAGMA table_info(metric_1_step_0_99)").fetchall()
        column_names = [col[1] for col in columns]
        expected_columns = ["rank", "step", "target_id", "mean", "max"]
        self.assertEqual(column_names, expected_columns)

        # 验证分区约束存在
        table_sql = db.conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='metric_1_step_0_99'"
        ).fetchone()[0]
        table_sql = table_sql.replace("\n", "")
        table_sql = ' '.join(table_sql.split())
        self.assertIn("CHECK(step BETWEEN 0 AND 99", table_sql)

        db.conn.close()

    def test_target_insertion_conflict(self):
        """测试目标插入冲突处理"""
        db = MonitorDB(self.db_path, 100)

        # 第一次插入
        db.conn.executemany(
            "INSERT OR IGNORE INTO monitoring_targets (vpp_stage, target_name, micro_step) VALUES (?, ?, ?)",
            [(1, "op1", 0), (2, "op2", 1)]
        )
        db.conn.commit()

        # 第二次插入相同目标
        db.conn.executemany(
            "INSERT OR IGNORE INTO monitoring_targets (vpp_stage, target_name, micro_step) VALUES (?, ?, ?)",
            [(1, "op1", 0), (3, "op3", 0)]
        )
        db.conn.commit()

        # 验证只有新目标被插入
        targets = db.conn.execute(
            "SELECT * FROM monitoring_targets").fetchall()
        self.assertEqual(len(targets), 3)

        db.conn.close()

    # 数据处理测试
    @patch("msprobe.pytorch.monitor.csv2db.read_csv")
    def test_process_single_rank_with_missing_data(self, mock_read_csv):
        """测试处理缺失数据的情况"""
        # 创建临时文件数据库
        test_db_path = os.path.join(self.temp_dir, "test_missing_data.db")
        conn = sqlite3.connect(test_db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "CREATE TABLE monitoring_targets (target_id INTEGER PRIMARY KEY, target_name TEXT, vpp_stage INTEGER, micro_step INTEGER)")
        conn.execute("INSERT INTO monitoring_targets VALUES (1, 'op1', 1, 0)")
        conn.execute("""
            CREATE TABLE metric_1_step_100_199 (
                rank INTEGER, step INTEGER, target_id INTEGER, mean REAL, max REAL,
                PRIMARY KEY (rank, step, target_id)
            ) WITHOUT ROWID
        """)
        conn.commit()
        conn.close()

        # 模拟CSV数据（包含缺失值）
        mock_read_csv.return_value = pd.DataFrame({
            "name": ["op1", "op1", "op3"],  # op3未在目标表中
            "vpp_stage": [1, 1, 3],
            "micro_step": [0, 0, 0],
            "step": [100, 101, 102],
            "mean": [0.5, None, 0.7],  # 缺失值
            "max": [1.0, 0.8, 0.9]
        })

        # 执行处理
        metric_id_dict = {"actv": [1, ["mean", "max"]]}
        target_dict = {("op1", 1, 0): 1}  # op3不存在
        process_single_rank(
            (0, [os.path.join(self.rank_dir, "actv_100-200.csv")]),
            metric_id_dict,
            target_dict,
            100,
            test_db_path  # 使用文件数据库路径
        )

        # 重新连接数据库验证结果
        conn = sqlite3.connect(test_db_path)
        result = conn.execute("SELECT * FROM metric_1_step_100_199").fetchall()

        self.assertEqual(len(result), 2)  # 只有两个有效行

        # 第一行数据完整
        self.assertEqual(result[0], (0, 100, 1, 0.5, 1.0))

        # 第二行有缺失值
        self.assertEqual(result[1][:3], (0, 101, 1))
        self.assertIsNone(result[1][3])  # mean为None
        self.assertEqual(result[1][4], 0.8)  # max存在

        conn.close()

    @patch("msprobe.pytorch.monitor.csv2db.read_csv")
    def test_process_single_rank_large_batch(self, mock_read_csv):
        """测试大批量数据处理"""
        # 创建内存数据库
        test_db_path = os.path.join(self.temp_dir, "test_missing_data.db")
        conn = sqlite3.connect(test_db_path)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            "CREATE TABLE monitoring_targets (target_id INTEGER PRIMARY KEY, target_name TEXT, vpp_stage INTEGER, micro_step INTEGER)")
        conn.execute("INSERT INTO monitoring_targets VALUES (1, 'op1', 1, 0)")
        conn.execute("""
            CREATE TABLE metric_1_step_0_59999 (
                rank INTEGER, step INTEGER, target_id INTEGER, mean REAL, max REAL,
                PRIMARY KEY (rank, step, target_id)
            ) WITHOUT ROWID
        """)
        conn.commit()

        # 生成大量数据 (大于BATCH_SIZE)
        num_rows = 60000
        data = {
            "name": ["op1"] * num_rows,
            "vpp_stage": [1] * num_rows,
            "micro_step": [0] * num_rows,
            "step": list(range(num_rows)),
            "mean": [0.5] * num_rows,
            "max": [1.0] * num_rows
        }
        mock_read_csv.return_value = pd.DataFrame(data)

        # 执行处理
        metric_id_dict = {"actv": [1, ["mean", "max"]]}
        target_dict = {("op1", 1, 0): 1}
        process_single_rank(
            (0, [os.path.join(self.rank_dir, "actv_0-59999.csv")]),
            metric_id_dict,
            target_dict,
            num_rows,
            test_db_path
        )

        # 验证所有数据都被插入
        result = conn.execute(
            "SELECT COUNT(*) FROM metric_1_step_0_59999").fetchone()
        self.assertEqual(result[0], num_rows)

    # 错误处理测试
    @patch("msprobe.pytorch.monitor.csv2db.logger")
    def test_process_single_rank_exception_handling(self, mock_logger):
        """测试处理过程中的异常处理"""
        # 模拟文件读取时抛出异常
        with patch("msprobe.pytorch.monitor.csv2db.read_csv", side_effect=Exception("Test error")):
            process_single_rank(
                (0, [os.path.join("invalid_step", "invalid_rank", "actv_300-300.csv")]),
                {"actv": (1, ["norm"])},
                {},
                100,
                ":memory:"
            )
        # 验证错误被记录
        mock_logger.error.assert_called_with("Error processing 0: Test error")

    @patch("msprobe.pytorch.monitor.csv2db.get_target_output_dir")
    def test_csv2db_with_invalid_step_partition(self, mock_get_dir):
        """测试无效step分区值"""
        mock_get_dir.return_value = {0: self.rank_dir}

        # 无效分区大小
        with self.assertRaises(ValueError):
            config = CSV2DBConfig(
                monitor_path=self.temp_dir,
                step_partition=0  # 无效值
            )
            csv2db(config)

        # 负分区大小
        with self.assertRaises(ValueError):
            config = CSV2DBConfig(
                monitor_path=self.temp_dir,
                step_partition=-100
            )
            csv2db(config)

    def test_global_stats_update(self):
        """测试全局统计更新"""
        # 模拟预扫描结果

        db = MonitorDB(self.db_path, 100)
        rank_files = db._pre_scan(
            {0: self.rank_dir, 1: self.rank_dir1},
            ["actv"],
            workers=1
        )

        # 验证只处理了有效文件
        self.assertEqual(len(rank_files), 2)

        # 验证全局统计
        stats = db.conn.execute(
            "SELECT stat_name, stat_value FROM global_stats"
        ).fetchall()
        stats_dict = dict(stats)

        self.assertEqual(stats_dict["max_rank"], 1)
        self.assertEqual(stats_dict["min_step"], 100)
        self.assertEqual(stats_dict["max_step"], 600)  # 根据文件名称落入
        self.assertEqual(stats_dict["step_partition_size"], 100)

    # 文件模式匹配测试
    def test_csv_file_pattern_matching(self):
        """测试CSV文件模式匹配"""
        valid_names = [
            "actv_100-200.csv",
            "grad_0-1000.csv",
            "param_updated_5000-6000.csv"
        ]

        invalid_names = [
            "actv_100_200.csv",  # 错误的分隔符
            "actv100-200.csv",   # 缺少下划线
            "invalid.csv",        # 不匹配的模式
            "actv_abc-def.csv"    # 非数字步骤
        ]

        pattern = re.compile(CSV_FILE_PATTERN)

        for name in valid_names:
            self.assertTrue(pattern.match(name), f"{name} should match")

        for name in invalid_names:
            self.assertIsNone(pattern.match(name), f"{name} should not match")
