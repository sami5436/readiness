"""Connect to Postgres and apply the SQL migrations."""

from pathlib import Path

import psycopg

from readiness.config import MIGRATIONS_DIR


def migrate(conn: psycopg.Connection, directory: Path = MIGRATIONS_DIR) -> list[str]:
    """Run each migration file that has not run yet, in name order. Return the new ones."""
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        " name text PRIMARY KEY,"
        " applied_at timestamptz NOT NULL DEFAULT now())"
    )
    applied = {name for (name,) in conn.execute("SELECT name FROM schema_migrations")}
    new_files = [path for path in sorted(directory.glob("*.sql")) if path.name not in applied]
    for path in new_files:
        conn.execute(path.read_bytes())
        conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
    return [path.name for path in new_files]
