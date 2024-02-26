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
from collections import namedtuple, OrderedDict
from dataclasses import fields, MISSING

from common_func.constant import Constant
from common_func.empty_class import EmptyClass
from common_func.tables_config import TablesConfig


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
    def judge_table_exists(curs: any, table_name: str) -> any:
        """
        judge table exists
        """
        if not isinstance(curs, sqlite3.Cursor):
            return False
        try:
            curs.execute("select count(*) from sqlite_master where type='table' and name=?", table_name)
            return curs.fetchone()[0]
        except sqlite3.Error as err:
            print("[ERROR] {}".format(err))
            return False

    @staticmethod
    def sql_generate_table(table_map: str):
        header_with_type_begin = "("
        header_with_type_end = ")"
        header_with_type_list = []
        if table_map in TablesConfig.DATA:
            items = TablesConfig.DATA[table_map]
            for item in items:
                header_with_type_list.append(item[0] + " " + item[1].split(",")[0])
            header_with_type_begin += ",".join(header_with_type_list)
            header_with_type_begin += header_with_type_end
            return header_with_type_begin

    @classmethod
    def check_tables_in_db(cls, db_path: any, *tables: any) -> bool:
        check_db_path_valid(db_path)
        conn, curs = cls.create_connect_db(db_path)
        if not (conn and curs):
            return False
        res = True
        for table in tables:
            if not cls.judge_table_exists(curs, table):
                res = False
                break
        cls.destroy_db_connect(conn, curs)
        return res

    @classmethod
    def create_tables(cls, db_path: any, *tables: any) -> bool:
        conn, curs = cls.create_connect_db(db_path)
        for table_name in tables:
            if not cls.judge_table_exists(curs, table_name):
                table_map = "{0}Map".format(table_name)
                header_with_type = cls.sql_generate_table(table_map)
                sql = "CREATE TABLE IF NOT EXISTS " + table_name + header_with_type
                cls.execute_sql(conn, sql)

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

    @staticmethod
    def executemany_sql(conn: any, sql: str, params: any) -> bool:
        """
        execute many sql once
        """
        try:
            if isinstance(conn, sqlite3.Connection):
                conn.cursor().executemany(sql, params)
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
                res = curs.execute(sql, param)
            else:
                res = curs.execute(sql)
        except sqlite3.Error as err:
            print(f"[ERROR] {err}")
            curs.row_factory = None
            return []
        try:
            if dto_class:
                tuple_dto = CustomizedNamedtupleFactory.generate_named_tuple_from_db(dto_class, res.description)
            while True:
                res = curs.fetchmany(cls.FETCH_SIZE)
                if dto_class:
                    data += [tuple_dto(*i) for i in res]
                else:
                    data += res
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


class CustomizedNamedtupleFactory:

    @staticmethod
    def generate_named_tuple_from_db(dto_class: type, description: any) -> any:
        description_set = {i[0] for i in description}
        extend_columns = OrderedDict()
        for item in fields(dto_class):
            if item.name not in description_set:
                if item.default == MISSING:
                    extend_columns[item.name] = None
                else:
                    extend_columns[item.name] = item.default
        field_names = [i[0] for i in description]
        field_names.extend(extend_columns.keys())
        defaults = [None] * len(description)
        defaults.extend(extend_columns.values())
        base_tuple = namedtuple(dto_class.__name__, field_names, defaults=defaults)
        extra_properties = {}
        for name in dir(dto_class):
            if isinstance(getattr(dto_class, name), property):
                extra_properties[name] = getattr(dto_class, name)
        return CustomizedNamedtupleFactory.enhance_namedtuple(base_tuple, extra_properties)

    @staticmethod
    def enhance_namedtuple(tuple_type: type, function_dict: dict):
        class_namespace = dict(tuple_type.__dict__)
        class_namespace.update(function_dict)
        class_namespace["replace"] = class_namespace.get("_replace")
        return type(tuple_type.__name__, (tuple,), class_namespace)

    @staticmethod
    def generate_named_tuple_from_dto(dto_class: type) -> any:
        extend_columns = OrderedDict()
        for item in fields(dto_class):
            if item.default == MISSING:
                extend_columns[item.name] = None
            else:
                extend_columns[item.name] = item.default
        fields_name = list(extend_columns.keys())
        defaults = [None] * len(fields_name)
        defaults.extend(extend_columns.values())
        base_tuple = namedtuple(dto_class.__name__, fields_name, defaults=defaults)
        return CustomizedNamedtupleFactory.enhance_namedtuple(base_tuple, fields_name)


def check_db_path_valid(path: str, is_create: bool = False, max_size: int = Constant.MAX_READ_DB_FILE_BYTES) -> bool:
    if os.path.islink(path):
        print(f'[ERROR] The db file path: {path} is link. Please check the path')
        return False
    if not is_create and not os.path.exists(path) and os.path.getsize(path) > max_size:
        print(f'[ERROR] The db file: {path} is too large to read. Please check the file')
        return False
    return True
