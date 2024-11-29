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
"""Test cluster analyse pytorch db"""
import json
import os
import sqlite3
import subprocess
import logging
from unittest import TestCase

import pandas as pd

from profiler.prof_common.path_manager import PathManager
from .ClusterCommunicationMatrixDb import ClusterCommunicationMatrixDb
from .ClusterStepTraceTimeDb import ClusterStepTraceTimeDb


class TestClusterAnalysePytorchDb(TestCase):
    """
       Test cluster analyse pytorch db
    """
    ST_DATA_PATH = os.getenv("MSTT_PROFILER_ST_DATA_PATH",
                             "/home/dcs-50/smoke_project_for_msprof_analyze/mstt_profiler/st_data/")
    CLUSTER_PATH = os.path.join(ST_DATA_PATH, "cluster_data_2_db")
    DB_DIR_PATH = os.path.join(os.path.abspath(os.path.dirname(__file__)),
                               "ClusterAnalyseDb")
    DB_PATH = ""
    STEP_TRACE_TIME_PATH = os.path.join(ST_DATA_PATH, "cluster_data_2_db", "cluster_analysis_output_text",
                                        "cluster_analysis_output", "cluster_step_trace_time.csv")
    COMMUNICATION_MATRIX_PATH = os.path.join(ST_DATA_PATH, "cluster_data_2_db", "cluster_analysis_output_text",
                                             "cluster_analysis_output", "cluster_communication_matrix.json")
    COMMUNICATION_PATH = os.path.join(ST_DATA_PATH, "cluster_data_2_db", "cluster_analysis_output_text",
                                      "cluster_analysis_output", "cluster_communication.json")
    COMMAND_SUCCESS = 0
    # db tables
    TABLE_CLUSTER_COMM_MATRIX = "ClusterCommunicationMatrix"
    TABLE_CLUSTER_COMM_TIME = "ClusterCommunicationTime"
    TABLE_CLUSTER_STEP_TRACE_TIME = "ClusterStepTraceTime"

    def setup_class(self):
        # generate db data
        PathManager.make_dir_safety(self.DB_DIR_PATH)
        cmd = ["msprof-analyze", "cluster", "-d", self.CLUSTER_PATH, "-m", "all",
               "--output_path", self.DB_DIR_PATH, "--data_simplification"]
        completed_process = subprocess.run(cmd, capture_output=True, shell=False, check=True)
        if completed_process.returncode != self.COMMAND_SUCCESS or not os.path.exists(self.DB_DIR_PATH):
            self.assertFalse(completed_process.returncode == self.COMMAND_SUCCESS,
                             msg="pytorch db cluster analyse task failed.")
        self.DB_PATH = os.path.join(self.DB_DIR_PATH, "cluster_analysis_output", "cluster_analysis.db")

    def teardown_class(self):
        pass

    def test_msprof_analyze_text_db_trace_time_compare(self):
        """
        Test case to compare the cluster step trace time from text file and database.
        """
        df = pd.read_csv(self.STEP_TRACE_TIME_PATH)
        query_count = "SELECT count(*) FROM ClusterStepTraceTime"
        self.assertEqual(len(df), self._select_count(self.DB_PATH, query_count),
                         "Cluster step trace time count wrong.")
        query = "SELECT * FROM ClusterStepTraceTime where type= 'rank' and [index] = 7"
        db_cluster_step_trace_time = self._select_by_query(self.DB_PATH, query, ClusterStepTraceTimeDb)
        text_cluster_step_trace_time = ClusterStepTraceTimeDb(*df.iloc[0])
        self.assertEqual(text_cluster_step_trace_time.type, db_cluster_step_trace_time.type,
                         "Cluster step trace time db vs text 'type' property wrong.")
        self.assertEqual(text_cluster_step_trace_time.index, db_cluster_step_trace_time.index,
                         "Cluster step trace time db vs text 'index' property wrong.")
        self.assertEqual(round(text_cluster_step_trace_time.computing), round(db_cluster_step_trace_time.computing),
                         "Cluster step trace time db vs text 'computing' property wrong.")
        self.assertEqual(int(text_cluster_step_trace_time.communication_not_overlapped) + 1,
                         round(db_cluster_step_trace_time.communication_not_overlapped),
                         "Cluster step trace time db vs text 'communication_not_overlapped' property wrong.")
        self.assertEqual(round(text_cluster_step_trace_time.overlapped), round(db_cluster_step_trace_time.overlapped),
                         "Cluster step trace time db vs text 'overlapped' property wrong.")
        self.assertEqual(round(text_cluster_step_trace_time.communication),
                         round(db_cluster_step_trace_time.communication),
                         "Cluster step trace time db vs text 'communication' property wrong.")
        self.assertEqual(round(text_cluster_step_trace_time.free), round(db_cluster_step_trace_time.free),
                         "Cluster step trace time db vs text 'free' property wrong.")
        self.assertEqual(round(text_cluster_step_trace_time.stage), round(db_cluster_step_trace_time.stage),
                         "Cluster step trace time db vs text 'stage' property wrong.")
        self.assertEqual(round(text_cluster_step_trace_time.bubble), round(db_cluster_step_trace_time.bubble),
                         "Cluster step trace time db vs text 'bubble' property wrong.")
        self.assertEqual(int(text_cluster_step_trace_time.communication_not_overlapped_and_exclude_receive) + 1,
                         round(db_cluster_step_trace_time.communication_not_overlapped_and_exclude_receive),
                         "Cluster step trace time db vs text 'communication_not_overlapped_and_exclude_receive' "
                         "property wrong.")

    def test_msprof_analyze_text_db_communication_matrix_compare(self):
        """
        Test case to compare the cluster communication matrix from text file and database.
        """
        query = ("SELECT * FROM ClusterCommunicationMatrix WHERE hccl_op_name = 'Total Op Info' and src_rank = 7 "
                 "and group_name = '15244899533746605158' and dst_rank = 4 and step = 'step'")
        db_cluster_communication_matrix = self._select_by_query(self.DB_PATH, query, ClusterCommunicationMatrixDb)
        query_count = ("SELECT count(*) FROM ClusterCommunicationMatrix WHERE hccl_op_name = 'Total Op Info' and "
                       "group_name = '15244899533746605158'")
        communication_matrix_json = self._read_json_file(self.COMMUNICATION_MATRIX_PATH)
        self.assertEqual(self._select_count(self.DB_PATH, query_count),
                         len(communication_matrix_json.get('(4, 5, 6, 7)')
                             .get('step').get('Total Op Info')),
                         "Cluster communication matrix db vs text count wrong.")
        text_cluster_communication_matrix = (communication_matrix_json.get('(4, 5, 6, 7)').get('step')
                                             .get('Total Op Info').get('7-4'))
        self.assertEqual(text_cluster_communication_matrix.get('Transport Type'),
                         db_cluster_communication_matrix.transport_type,
                         "Cluster communication matrix db vs text 'Transport Type' property wrong.")
        self.assertEqual(round(text_cluster_communication_matrix.get('Transit Time(ms)')),
                         round(db_cluster_communication_matrix.transit_time),
                         "Cluster communication matrix db vs text 'Transit Time' property wrong.")
        self.assertEqual(round(text_cluster_communication_matrix.get('Transit Size(MB)')),
                         round(db_cluster_communication_matrix.transit_size),
                         "Cluster communication matrix db vs text 'Transit Size' property wrong.")
        self.assertEqual(round(text_cluster_communication_matrix.get('Bandwidth(GB/s)')),
                         round(db_cluster_communication_matrix.bandwidth),
                         "Cluster communication matrix db vs text 'Bandwidth' property wrong.")

    def _select_count(self, db_path: str, query: str):
        """
        Execute a SQL query to count the number of records in the database.
        """
        conn, cursor = self._create_connect_db(db_path)
        cursor.execute(query)
        count = cursor.fetchone()
        self._destroy_db_connect(conn, cursor)
        return count[0]

    def _select_by_query(self, db_path: str, query: str, db_class):
        """
        Execute a SQL query and return the first record as an instance of db_class.
        """
        conn, cursor = self._create_connect_db(db_path)
        cursor.execute(query)
        rows = cursor.fetchall()
        dbs = [db_class(*row) for row in rows]
        self._destroy_db_connect(conn, cursor)
        return dbs[0]

    def _read_json_file(self, file_path):
        """
        Read a JSON file and return the data as a Python object.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                data = json.load(file)
                return data
        except FileNotFoundError:
            logging.error("File %s not found.", file_path)
            return None
        except json.JSONDecodeError:
            logging.error("File %s not a valid JSON format.", file_path)
            return None
        except Exception as e:
            logging.error("File %s an error occurred in: %s", file_path, e)
            return None

    def _create_connect_db(self, db_file: str) -> tuple:
        """
        Create a connection to the SQLite database.
        """
        try:
            conn = sqlite3.connect(db_file)
            curs = conn.cursor()
            return conn, curs
        except sqlite3.Error as e:
            logging.error("Unable to connect to database: %s", e)
            return None, None

    def _destroy_db_connect(self, conn: any, curs: any) -> None:
        """
        Close the database connection and cursor.
        """
        try:
            if isinstance(curs, sqlite3.Cursor):
                curs.close()
        except sqlite3.Error as err:
            logging.error("[ERROR] %s", err)
        try:
            if isinstance(conn, sqlite3.Connection):
                conn.close()
        except sqlite3.Error as err:
            logging.error("[ERROR] %s", err)