"""Data quality checks. Each file in checks/ is a query that returns the rows that break a rule."""
from pathlib import Path

import psycopg

from .config import CHECKS_DIR


def run_checks(conn: psycopg.Connection, checks_dir: Path = CHECKS_DIR) -> dict[str, int]:
    """Return {check name: number of failing rows}."""
    results = {}
    for path in sorted(checks_dir.glob("*.sql")):
        failing = conn.execute(f"select count(*) from ({path.read_text().rstrip().rstrip(';')}) as failing").fetchone()[0]
        results[path.stem] = failing
    return results
