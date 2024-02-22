# Copyright (c) 2023, Huawei Technologies Co., Ltd.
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

import os
import sqlite3
from collections import namedtuple
from dataclasses import fields

from common_func.constant import Constant
from common_func.empty_class import EmptyClass


class DBManager:
    """
    class to manage DB operation
    """
    FETCH_SIZE = 10000
    INSERT_SIZE = 10000
    MAX_ROW_COUNT = 100000000

    @staticmethod
    def create_connect_db(db_path: str) -> tuple:
        """
        create and connect database
        """
        if check_db_path_valid(db_path):
            try:
                conn = sqlite3.connect(db_path)
            except sqlite3.Error as err:
                print(f"[ERROR] {err}")
                return EmptyClass("empty conn"), EmptyClass("empty curs")
            try:
                if isinstance(conn, sqlite3.Connection):
                    curs = conn.cursor()
                    os.chmod(db_path, Constant.FILE_AUTHORITY)
                    return conn, curs
            except sqlite3.Error as err:
                print(f"[ERROR] {err}")
                return EmptyClass("empty conn"), EmptyClass("empty curs")
        return EmptyClass("empty conn"), EmptyClass("empty curs")

    @staticmethod
    def destroy_db_connect(conn: any, curs: any) -> None:
        """
        destroy db connection
        """
        try:
            if isinstance(curs, sqlite3.Cursor):
                curs.close()
        except sqlite3.Error as err:
            print(f"[ERROR] {err}")
        try:
            if isinstance(conn, sqlite3.Connection):
                conn.close()
        except sqlite3.Error as err:
            print(f"[ERROR] {err}")

    @staticmethod
    def execute_sql(conn: any, sql: str, params: any = None) -> bool:
        """
        execute sql
        """
        try:
            if isinstance(conn, sqlite3.Connection):
                if params:
                    conn.cursor().execute(sql, params)
                else:
                    conn.cursor().execute(sql)
                conn.commit()
                return True
        except sqlite3.Error as err:
            print(f"[ERROR] {err}")
            return False
        print("[ERROR] conn is invalid param")
        return False

    @classmethod
    def fetch_all_data(cls: any, curs: any, sql: str, param: tuple = None, dto_class: any = None) -> list:
        """
        fetch 10000 num of data from db each time to get all data
        """
        if not isinstance(curs, sqlite3.Cursor):
            return []
        data = []
        try:
            if param:
                curs.execute(sql, param)
            else:
                curs.execute(sql)
        except sqlite3.Error as err:
            print(f"[ERROR] {err}")
            curs.row_factory = None
            return []
        try:
            while True:
                res = curs.fetchmany(cls.FETCH_SIZE)
                if dto_class:
                    field_names = [item.name for item in fields(dto_class)]
                    dto = namedtuple(dto_class.__name__, field_names)
                    data.extend([dto(*item) for item in res])
                else:
                    data.extend(res)
                if len(data) > cls.MAX_ROW_COUNT:
                    print("[WARRING] The records count in the table exceeds the limit!")
                if len(res) < cls.FETCH_SIZE:
                    break
            return data
        except sqlite3.Error as err:
            print(f"[ERROR] {err}")
            return []
        finally:
            curs.row_factory = None


def check_db_path_valid(path: str, max_size: int = Constant.MAX_READ_DB_FILE_BYTES) -> bool:
    if not os.path.exists(path):
        print(f'[ERROR] The db file path: {path} does not exist. Please check the path')
        return False
    if os.path.islink(path):
        print(f'[ERROR] The db file path: {path} is link. Please check the path')
        return False
    if os.path.getsize(path) > max_size:
        print(f'[ERROR] The db file: {path} is too large to read. Please check the file')
        return False
    return True
