# Database migration workflow

The server now boots SQLite with a two-stage process:

1. `resource/db_init_sqlite.sql` lays down the baseline schema when a brand-new
   database file does not exist yet.
2. `src/configs/db.py` scans `resource/db_migrations` and executes every
   migration file whose numeric prefix is greater than the current
   `PRAGMA user_version`. The runner updates `user_version` after each successful
   migration so every script runs exactly once.

## Writing a migration

1. Pick the next incremental version (e.g. the last applied version is `001`, so
   create `002_add_foo_column.sql`). Prefixes must stay zero-padded numbers so
   lexicographical order matches execution order.
2. Place the file inside `resource/db_migrations/`.
3. Use either SQL (`.sql`) scripts or Python (`.py`) scripts:
   - SQL migrations are executed with `sqlite3.Connection.executescript`.
   - Python migrations receive an open `sqlite3.Connection` in the global name
     `connection`, so complex operations/conditionals are easy to express.
4. Keep migrations idempotent when practical. Python migrations can inspect
   `PRAGMA table_info` or run queries before making changes¡ªsee
   `001_add_project_description.py` for a reference.
5. Update ORM models (`src/models/models.py`) and the bootstrap SQL file so new
   installs already contain the latest schema. Existing users will move forward
   via the migration you just added.
6. Run the server (or call `init_database()` inside a REPL) once to verify the
   migration executes and `PRAGMA user_version` reflects the new version.

## Operational notes

- The migration runner is invoked automatically whenever the VS Code back-end
  starts, so user data stays intact during upgrades.
- The runner creates the `resource/db_migrations` directory if it exists in the
  package; do not delete previous scripts, because they document how to move
  older installations forward.
- If a migration fails, the change is rolled back and the plug-in logs will show
  which file failed so it can be fixed before retrying.
