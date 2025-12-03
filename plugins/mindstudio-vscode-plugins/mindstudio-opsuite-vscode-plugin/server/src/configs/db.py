#  Copyright (c) 2025 Huawei Technologies Co., Ltd.
#
#  This source code is licensed under the MIT license found in the
#  LICENSE file in the root directory of this source tree.
#  ==============================================================================
import os
import re
import runpy
import sqlite3
from typing import List, Tuple

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import DbConfig, get_resource_path
from .log import app_logger


engine = create_engine(DbConfig.DATABASE_URI, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

REQUIRED_TABLES = [
    "t_project",
    "t_config",
    "t_task_record",
    "t_op",
    "t_sanitizer",
    "t_sanitizer_detail",
    "t_opprof",
]

MIGRATIONS_DIR = get_resource_path("resource/db_migrations")
MIGRATION_PATTERN = re.compile(r"(\d+)_.*\.(sql|py)$", re.IGNORECASE)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_database() -> bool:
    """Ensure base schema exists and run any pending migrations."""

    os.makedirs(os.path.dirname(DbConfig.DATABASE_PATH), exist_ok=True)

    if not _ensure_schema_initialized():
        return False

    return apply_pending_migrations()


def _ensure_schema_initialized() -> bool:
    inspector = inspect(engine)
    tables = inspector.get_table_names()

    if all(table in tables for table in REQUIRED_TABLES):
        app_logger.info("Database already initialized; checking for migrations.")
        return True

    sql_file = get_resource_path("resource/db_init_sqlite.sql")
    if not os.path.exists(sql_file):
        app_logger.error("SQL bootstrap file %s was not found", sql_file)
        return False

    app_logger.info("Database not initialized; applying bootstrap SQL script.")
    try:
        with open(sql_file, "r", encoding="utf-8") as f:
            sql_script = f.read()

        with sqlite3.connect(DbConfig.DATABASE_PATH) as conn:
            conn.executescript(sql_script)
            conn.commit()
    except Exception:
        app_logger.exception("Database bootstrap failed.")
        return False

    app_logger.info("Database bootstrap completed successfully.")
    return True


def apply_pending_migrations() -> bool:
    if not os.path.isdir(MIGRATIONS_DIR):
        app_logger.info("No migration directory found; skipping schema migrations.")
        return True

    migrations = _discover_migrations(MIGRATIONS_DIR)
    if not migrations:
        app_logger.info("No migration files detected; database is up to date.")
        return True

    conn = sqlite3.connect(DbConfig.DATABASE_PATH)
    try:
        current_version = _get_schema_version(conn)
        app_logger.info("Current schema version: %s", current_version)

        executed_any = False
        for version, file_path, file_type in migrations:
            if version <= current_version:
                continue

            file_name = os.path.basename(file_path)
            app_logger.info("Applying migration %s (version %s)", file_name, version)
            try:
                with conn:
                    if file_type == "sql":
                        _apply_sql_migration(conn, file_path)
                    elif file_type == "py":
                        _apply_python_migration(conn, file_path)
                    else:
                        raise ValueError(f"Unsupported migration type: {file_type}")
                    _set_schema_version(conn, version)
            except Exception:
                app_logger.exception("Migration %s failed; rolling back.", file_name)
                return False

            executed_any = True
            current_version = version

        if not executed_any:
            app_logger.info("No new migrations to apply.")
        else:
            app_logger.info("Database migrated to version %s.", current_version)

        return True
    finally:
        conn.close()


def _discover_migrations(migrations_dir: str) -> List[Tuple[int, str, str]]:
    files: List[Tuple[int, str, str]] = []
    for file_name in os.listdir(migrations_dir):
        match = MIGRATION_PATTERN.match(file_name)
        if not match:
            continue
        version = int(match.group(1))
        files.append(
            (version, os.path.join(migrations_dir, file_name), match.group(2).lower())
        )

    seen = {}
    for version, path, _ in files:
        if version in seen:
            raise ValueError(
                f"Duplicate migration version {version} in {seen[version]} and {path}"
            )
        seen[version] = path

    return sorted(files, key=lambda item: item[0])


def _apply_sql_migration(conn: sqlite3.Connection, file_path: str) -> None:
    with open(file_path, "r", encoding="utf-8") as sql_file:
        script = sql_file.read()
    conn.executescript(script)


def _apply_python_migration(conn: sqlite3.Connection, file_path: str) -> None:
    run_globals = {"connection": conn}
    runpy.run_path(file_path, init_globals=run_globals)


def _get_schema_version(conn: sqlite3.Connection) -> int:
    cursor = conn.execute("PRAGMA user_version;")
    row = cursor.fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def _set_schema_version(conn: sqlite3.Connection, version: int) -> None:
    conn.execute(f"PRAGMA user_version = {version}")
