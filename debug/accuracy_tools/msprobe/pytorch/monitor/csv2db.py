# Copyright (c) 2025-2026, Huawei Technologies Co., Ltd.
# All rights reserved.
#
# Licensed under the Apache License, Version 2.0  (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
# http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
import datetime
import os
import re
import sqlite3
from collections import OrderedDict, defaultdict
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from typing import List, Optional

import pytz
from msprobe.core.common.const import MonitorConst
from msprobe.core.common.file_utils import (
    create_directory,
    read_csv,
    recursive_chmod,
    remove_path,
)
from msprobe.core.common.utils import is_int
from msprobe.pytorch.common.log import logger
from msprobe.pytorch.monitor.utils import get_target_output_dir
from tqdm import tqdm

all_data_type_list = [
    "actv", "actv_grad", "exp_avg", "exp_avg_sq",
    "grad_unreduced", "grad_reduced", "param_origin", "param_updated",
    "linear_hook", "norm_hook", "proxy_model", "token_hook", "attention_hook"
]
DEFAULT_INT_VALUE = 0
MAX_PROCESS_NUM = 128
CSV_FILE_PATTERN = r"(\w+)_(\d+)-(\d+)\.csv"
BATCH_SIZE = 50000


def check_process_num(process_num):
    if not is_int(process_num) or process_num <= 0:
        raise ValueError(
            f"process_num is not a positive integer")
    if process_num > MAX_PROCESS_NUM:
        raise ValueError(
            f"The maximum supported process_num is {MAX_PROCESS_NUM}, current value: {process_num}.")


def check_step_partition(step_partition):
    if not is_int(step_partition) or step_partition <= 0:
        raise ValueError(
            f"step_partition is not a positive integer")


def check_data_type_list(data_type_list):
    if data_type_list is None or data_type_list == []:
        logger.info(
            f"data_type_list is None, use default all_data_type_list: {all_data_type_list}")
        return
    if not isinstance(data_type_list, list):
        raise ValueError(f"data_type_list({data_type_list}) is not a list")
    for data_type in data_type_list:
        if data_type not in all_data_type_list:
            raise ValueError(
                f"data type({data_type}) is not supported, supported data type: {all_data_type_list}")


def update_with_order_dict(main_dict, new_list):
    for item in new_list:
        if item not in main_dict:
            main_dict[item] = None
    return main_dict


def get_ordered_stats(stats):
    if not isinstance(stats, Iterable):
        return []
    return [stat for stat in MonitorConst.OP_MONVIS_SUPPORTED if stat in stats]


def pre_scan_single_rank(rank, files):
    metrics = set()
    min_step = None
    max_step = 0
    metric_stats = defaultdict(set)
    targets = OrderedDict()

    for file_path in files:
        file_name = os.path.basename(file_path)
        match = re.match(CSV_FILE_PATTERN, file_name)
        if not match:
            continue
        metric_name, step_start, step_end = match.groups()

        step_start, step_end = int(step_start), int(step_end)
        metrics.add(metric_name)
        min_step = step_start if min_step is None or min_step > step_start else min_step
        max_step = step_end if max_step < step_end else max_step

        data = read_csv(file_path)
        stats = [k for k in data.keys() if k in MonitorConst.OP_MONVIS_SUPPORTED]
        metric_stats[metric_name].update(stats)

        for _, row in data.iterrows():
            name = row[MonitorConst.HEADER_NAME]
            vpp_stage = int(row['vpp_stage'])
            micro_step = int(row.get('micro_step', DEFAULT_INT_VALUE))
            target = (vpp_stage, name, micro_step)
            if target not in targets:
                targets[target] = None

    return {
        'max_rank': int(rank),
        'metrics': metrics,
        'min_step': min_step,
        'max_step': max_step,
        'metric_stats': metric_stats,
        'targets': list(targets.keys())
    }


def process_single_rank(task, metric_id_dict, target_dict, step_partition_size, db_path):
    rank, files = task
    total_inserted = 0  # 跟踪插入行数

    # 优化连接配置
    conn = sqlite3.connect(db_path, timeout=300)
    conn.execute("PRAGMA journal_mode = WAL")  # WAL模式提高并发性
    conn.execute("PRAGMA synchronous = OFF")   # 关闭同步提升速度
    conn.execute("PRAGMA cache_size = -200000")  # 200MB缓存
    conn.execute("PRAGMA temp_store = MEMORY")

    # 使用字典跟踪每个表的批处理数据
    table_batches = defaultdict(list)

    try:
        for file in files:
            filename = os.path.basename(file)
            match = re.match(CSV_FILE_PATTERN, filename)
            if not match:
                continue
            metric_name, _, _ = match.groups()

            metric_info = metric_id_dict.get(metric_name)
            if not metric_info:
                continue
            metric_id, stats = metric_info

            for row_id, row in read_csv(file).iterrows():
                name = row.get(MonitorConst.HEADER_NAME)
                vpp_stage = int(row['vpp_stage'])
                micro_step = int(row.get('micro_step', DEFAULT_INT_VALUE))
                target_id = target_dict.get((name, vpp_stage, micro_step))
                if not target_id:
                    continue

                step = int(row['step'])
                try:
                    data = [rank, step, target_id] + [
                        float(row[stat]) if stat in row else None for stat in stats
                    ]
                except ValueError as e:
                    logger.error(
                        "CSV float conversion failed | "
                        f"file={file}:{row_id+2}| "
                        f"error={str(e)} "
                    )
                    continue

                # 计算表名
                partition_start = (
                    step // step_partition_size) * step_partition_size
                table_name = f"metric_{metric_id}_step_{partition_start}_{partition_start + step_partition_size - 1}"

                # 添加到批处理
                table_batches[table_name].append(tuple(data))

                # 当表批处理达到阈值时执行插入
                if len(table_batches[table_name]) >= BATCH_SIZE:
                    with conn:  # 显式事务控制
                        placeholders = ', '.join(
                            ['?'] * len(table_batches[table_name][0]))
                        conn.executemany(
                            f"INSERT INTO {table_name} VALUES ({placeholders})",
                            table_batches[table_name]
                        )
                    total_inserted += len(table_batches[table_name])
                    table_batches[table_name] = []  # 清空批处理

        # 插入剩余数据
        with conn:
            for table_name, rows in table_batches.items():
                if rows:
                    placeholders = ', '.join(['?'] * len(rows[0]))
                    conn.executemany(
                        f"INSERT INTO {table_name} VALUES ({placeholders})",
                        rows
                    )
                    total_inserted += len(rows)

        logger.info(f"Rank {rank} inserted {total_inserted} rows")
    except Exception as e:
        logger.error(f"Error processing {rank}: {e}")
        if conn:
            conn.rollback()  # 错误时回滚事务
    finally:
        conn.close()


class MonitorDB:
    def __init__(self, db_path, step_partition_size):
        self.db_path = db_path
        self.step_partition_size = step_partition_size
        self.conn = self._get_connection()
        self._init_schema()

    @staticmethod
    def _get_metric_table_name(metric_id, step_start, step_end):
        return f"metric_{metric_id}_step_{step_start}_{step_end}"

    def import_data(self, data_dirs, data_type_list, workers=4):
        # 在主进程中查询 metric_id_dict 和 target_dict
        rank_tasks = self._pre_scan(data_dirs, data_type_list, workers)
        # 获得扫描的Metric信息
        try:
            metric_id_dict = self.conn.execute(
                "SELECT m.metric_id, m.metric_name, GROUP_CONCAT(ms.stat_name) "
                "FROM monitoring_metrics m "
                "LEFT JOIN metric_stats ms ON m.metric_id = ms.metric_id "
                "GROUP BY m.metric_id"
            ).fetchall()
        except sqlite3.OperationalError as e:
            logger.error(f"Failed to execute metric_id_dict query: {str(e)}")
            return

        metric_id_dict = {
            row[1]: [row[0], get_ordered_stats(row[2].split(','))]
            for row in metric_id_dict
        }
        try:
            target_dict = self.conn.execute(
                "SELECT target_id, target_name, vpp_stage, micro_step FROM monitoring_targets"
            ).fetchall()
        except sqlite3.OperationalError as e:
            logger.error(f"Failed to execute target_dict query: {str(e)}")
            return

        target_dict = {(row[1], row[2], row[3]): row[0] for row in target_dict}

        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = []
            for rank, files in rank_tasks.items():
                future = executor.submit(
                    process_single_rank,
                    (rank, files),
                    metric_id_dict,
                    target_dict,
                    self.step_partition_size,
                    self.db_path
                )
                futures.append(future)
            for _ in tqdm(as_completed(futures), total=len(futures), desc="Processing ranks"):
                pass

    def _get_connection(self):
        """SQLite性能优化配置"""
        conn = sqlite3.connect(self.db_path, timeout=300)
        # 关键性能参数
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = OFF")
        conn.execute("PRAGMA cache_size = -2000")
        conn.execute("PRAGMA temp_store = MEMORY")
        conn.execute("PRAGMA auto_vacuum = FULL")
        return conn

    def _init_schema(self):
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_targets (
            target_id INTEGER PRIMARY KEY AUTOINCREMENT,
            target_name TEXT NOT NULL,
            vpp_stage INTEGER NOT NULL,
            micro_step INTEGER NOT NULL DEFAULT 0,
            UNIQUE(target_name, vpp_stage, micro_step) 
        )""")
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS monitoring_metrics (
            metric_id INTEGER PRIMARY KEY AUTOINCREMENT,
            metric_name TEXT UNIQUE NOT NULL
        )""")
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS metric_stats (
            metric_id INTEGER NOT NULL,
            stat_name TEXT NOT NULL,
            PRIMARY KEY (metric_id, stat_name),
            FOREIGN KEY (metric_id) REFERENCES monitoring_metrics(metric_id)
        ) WITHOUT ROWID""")
        self.conn.execute("""
        CREATE TABLE IF NOT EXISTS global_stats (
            stat_name TEXT PRIMARY KEY,
            stat_value INTEGER NOT NULL
        ) WITHOUT ROWID""")
        self.conn.executemany(
            "INSERT OR IGNORE INTO global_stats VALUES (?, ?)",
            [('max_rank', 0), ('min_step', 0), ('max_step', 0),
             ('step_partition_size', self.step_partition_size)]
        )
        self.conn.commit()

    def _pre_scan(self, data_dirs, data_type_list, workers=1):
        """Pre-scan all targets, metrics, and statistics"""
        logger.info("Scanning dimensions...")
        rank_files = defaultdict(list)

        for rank, dir_path in data_dirs.items():
            files = os.listdir(dir_path)
            for file in files:
                match = re.match(CSV_FILE_PATTERN, file)
                if not match:
                    continue
                metric_name, _, _ = match.groups()
                if metric_name not in data_type_list:
                    continue
                rank_files[rank].append(os.path.join(dir_path, file))

        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = {
                executor.submit(pre_scan_single_rank, rank, files): rank
                for rank, files in rank_files.items()
            }
            results = []
            with tqdm(total=len(futures), desc="Pre-scanning ranks") as pbar:
                for future in as_completed(futures):
                    rank = futures[future]
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        logger.error(f"Error pre-scanning rank {rank}: {e}")
                    pbar.update(1)

        targets = OrderedDict()
        metrics = set()
        min_step = None
        max_step = 0
        max_rank = 0
        metric_stats = defaultdict(set)

        for rank_result in results:
            max_rank = max(max_rank, rank_result['max_rank'])
            metrics.update(rank_result['metrics'])
            min_step = rank_result['min_step'] if min_step is None or min_step > rank_result['min_step'] else min_step
            max_step = rank_result['max_step'] if max_step < rank_result['max_step'] else max_step
            for metric, stats in rank_result['metric_stats'].items():
                metric_stats[metric].update(stats)
            targets = update_with_order_dict(targets, rank_result['targets'])

        # Batch insert dimensions
        self.conn.executemany(
            "INSERT OR IGNORE INTO monitoring_targets (vpp_stage, target_name, micro_step) VALUES (?, ?, ?)",
            [m for m in targets]
        )
        self.conn.executemany(
            "INSERT OR IGNORE INTO monitoring_metrics (metric_name) VALUES (?)",
            [(m,) for m in metrics]
        )

        # Insert metric-stat relationships
        for metric, stats in metric_stats.items():
            # Get metric_id
            metric_id = self._get_metric_id(metric)
            ordered_stats = get_ordered_stats(stats)

            # Insert statistics
            self.conn.executemany(
                "INSERT OR IGNORE INTO metric_stats (metric_id, stat_name) VALUES (?, ?)",
                [(metric_id, stat) for stat in ordered_stats]
            )

            # 计算需要创建的分区范围
            first_partition = min_step // self.step_partition_size
            last_partition = max_step // self.step_partition_size

            # 为每个分区创建一次表
            for partition in range(first_partition, last_partition + 1):
                step_start = partition * self.step_partition_size
                self._create_metric_table(metric_id, step_start, ordered_stats)

        self.conn.commit()
        self._update_global_stats(max_rank, min_step, max_step)
        return rank_files

    def _create_metric_table(self, metric_id, partition_start_step, stats):
        """创建按分区划分的指标表"""
        table_name = self._get_metric_table_name(
            metric_id,
            partition_start_step,
            partition_start_step + self.step_partition_size - 1
        )
        if not self._table_exists(table_name):
            stat_columns = [f"{stat} REAL DEFAULT NULL" for stat in stats]
            create_sql = f"""
            CREATE TABLE IF NOT EXISTS {table_name} (
                rank INTEGER NOT NULL,
                step INTEGER NOT NULL CHECK(step BETWEEN {partition_start_step} 
                    AND {partition_start_step + self.step_partition_size - 1}),
                target_id INTEGER NOT NULL,
                {', '.join(stat_columns)},
                PRIMARY KEY (rank, step, target_id),
                FOREIGN KEY (target_id) REFERENCES monitoring_targets(target_id)
            ) WITHOUT ROWID
            """
            self.conn.execute(create_sql)
            self.conn.commit()
        return table_name

    def _table_exists(self, table_name: str) -> bool:
        cursor = self.conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
            (table_name,)
        )
        return cursor.fetchone() is not None

    def _update_global_stats(self, max_rank, min_step, max_step):
        min_step = 0 if min_step is None else min_step
        with self.conn:
            self.conn.execute(
                "UPDATE global_stats SET stat_value = ? WHERE stat_name = 'max_rank'",
                (max_rank,)
            )
            self.conn.execute(
                "UPDATE global_stats SET stat_value = ? WHERE stat_name = 'max_step'",
                (max_step,)
            )
            self.conn.execute(
                "UPDATE global_stats SET stat_value = ? WHERE stat_name = 'min_step'",
                (min_step,)
            )

    def _get_metric_id(self, metric_name):
        cursor = self.conn.execute(
            "SELECT metric_id FROM monitoring_metrics WHERE metric_name = ?",
            (metric_name,)
        )
        result = cursor.fetchone()
        return result[0] if result else None


@dataclass
class CSV2DBConfig:
    monitor_path: str
    time_start: Optional[str] = None
    time_end: Optional[str] = None
    process_num: int = 1
    data_type_list: Optional[List[str]] = None
    output_dirpath: Optional[str] = None
    step_partition: int = 500


def csv2db(config: CSV2DBConfig):
    check_process_num(config.process_num)
    check_step_partition(config.step_partition)
    check_data_type_list(config.data_type_list)

    target_output_dirs = get_target_output_dir(
        config.monitor_path, config.time_start, config.time_end)

    if config.output_dirpath is None:
        local_tz = pytz.timezone("Asia/Shanghai")
        cur_time = datetime.datetime.now(local_tz).strftime("%b%d_%H-%M-%S")
        config.output_dirpath = os.path.join(
            config.monitor_path, f"{cur_time}-csv2db")

    create_directory(config.output_dirpath)
    db_path = os.path.join(config.output_dirpath, "monitor_metrics.db")

    if os.path.exists(db_path):
        remove_path(db_path)
        logger.warning(f"Existing path {db_path} will be recovered")

    db = MonitorDB(db_path, config.step_partition)
    try:
        db.import_data(target_output_dirs,
                       config.data_type_list if config.data_type_list else all_data_type_list,
                       workers=config.process_num)
    finally:
        db.conn.close()

    recursive_chmod(config.output_dirpath)
    logger.info(f"Output has been saved to: {config.output_dirpath}")
