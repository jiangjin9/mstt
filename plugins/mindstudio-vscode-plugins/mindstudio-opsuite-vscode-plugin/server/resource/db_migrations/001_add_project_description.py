import sqlite3

conn = connection  # provided by migration runner
columns = {row[1] for row in conn.execute("PRAGMA table_info(t_project);")}
if "description" not in columns:
    conn.execute("ALTER TABLE t_project ADD COLUMN description TEXT")
