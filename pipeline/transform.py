"""Run the SQL files in sql/ in name order. Every file is safe to run again."""
from pathlib import Path

import psycopg

from .config import SQL_DIR


def run_sql_files(conn: psycopg.Connection, sql_dir: Path = SQL_DIR, only: str | None = None) -> list[str]:
    done = []
    for path in sorted(sql_dir.glob("*.sql")):
        if only and not path.name.startswith(only):
            continue
        conn.execute(path.read_text())
        done.append(path.name)
    return done
