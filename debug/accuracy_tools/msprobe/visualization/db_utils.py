# Copyright (c) 2024-2025, Huawei Technologies Co., Ltd.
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

import sqlite3
import json
from msprobe.core.common.log import logger
from msprobe.visualization.utils import GraphConst
from msprobe.visualization.builder.msprobe_adapter import format_node_data


def to_db(db_name, create_table_sql, insert_sql, data, db_insert_size=1000):
    conn = sqlite3.connect(db_name)
    cursor = conn.cursor()
    cursor.execute(create_table_sql)

    try:
        if len(data) == 1:
            cursor.execute(insert_sql, data[0])
            conn.commit()
        else:
            for i in range(0, len(data), db_insert_size):
                batch = data[i:i + db_insert_size]
                cursor.executemany(insert_sql, batch)
                conn.commit()
    except sqlite3.Error as e:
        logger.error(f"An sqlite3 error occurred: {e}")
        conn.close()
        raise RuntimeError()
    else:
        conn.close()


def node_to_db(graph, db_name):
    create_table_sql = """
        CREATE TABLE IF NOT EXISTS tb_nodes (
            id TEXT PRIMARY KEY,
            graph_id TEXT NOT NULL,
            node_order INTEGER NOT NULL,
            node_name TEXT NOT NULL,
            node_type TEXT NOT NULL,
            upnode TEXT NOT NULL,
            precision_index INTEGER,
            overflow_level TEXT,
            micro_step_id INTEGER NOT NULL,
            matched_node_link TEXT,
            stack_info TEXT,
            matched_distributed TEXT,
            modified INTEGER NOT NULL,
            input_data TEXT,
            output_data TEXT,
            data_source TEXT,
            dump_data_dir TEXT,
            step INTEGER NOT NULL,
            rank INTEGER NOT NULL
        );
        """
    insert_sql = """
                INSERT INTO tb_nodes (id, graph_id, node_order, node_name, node_type, upnode, precision_index,
                 overflow_level, micro_step_id, matched_node_link, stack_info, matched_distributed, modified, 
                 input_data, output_data, data_source, dump_data_dir, step, rank)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """
    data = []
    for i, node in enumerate(graph.node_map.values()):
        data.append((get_node_unique_id(graph, node), get_graph_unique_id(graph), i, node.id, node.op.value,
                     get_node_unique_id(graph, node.upnode) if node.upnode else '',
                     node.data.get(GraphConst.JSON_INDEX_KEY), node.data.get(GraphConst.OVERFLOW_LEVEL),
                     node.micro_step_id if node.micro_step_id is not None else 0, json.dumps(node.matched_node_link),
                     json.dumps(node.stack_info), json.dumps(node.matched_distributed), 0,
                     json.dumps(format_node_data(node.input_data)), json.dumps(format_node_data(node.output_data)),
                     graph.data_source, graph.data_path, graph.step, graph.rank))
    to_db(db_name, create_table_sql, insert_sql, data)


def config_to_db(config, db_name):
    create_table_sql = """
        CREATE TABLE IF NOT EXISTS tb_config (
            id TEXT PRIMARY KEY,
            graph_type TEXT NOT NULL,
            task TEXT,
            tool_tip TEXT,
            micro_steps INTEGER,
            overflow_check INTEGER,
            node_colors TEXT NOT NULL
        );
        """
    insert_sql = """
                INSERT OR IGNORE INTO tb_config (id, graph_type, task, tool_tip, micro_steps, overflow_check, 
                node_colors)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """
    data = [("1", "compare" if config.graph_b else "build", config.task, config.tool_tip, config.micro_steps,
             config.overflow_check, json.dumps(config.node_colors))]
    to_db(db_name, create_table_sql, insert_sql, data)


def get_graph_unique_id(graph):
    return f'{graph.data_source}{graph.step}{graph.rank}'


def get_node_unique_id(graph, node):
    return f'{graph.data_source}{graph.step}{graph.rank}{node.id}'
