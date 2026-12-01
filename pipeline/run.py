"""Run the whole pipeline: schemas, load, transform, checks, report."""
import sys

import psycopg

from .checks import run_checks
from .config import database_url
from .load import load_all
from .report import write_report
from .transform import run_sql_files


def run(conn: psycopg.Connection, raw_dir=None, write=True) -> dict[str, int]:
    """Run every step in one transaction. Roll back and raise if a check fails."""
    run_sql_files(conn, only="00")
    loaded = load_all(conn, raw_dir) if raw_dir else load_all(conn)
    for name, rows in loaded.items():
        print(f"loaded   {name}: {rows} rows")
    for name in run_sql_files(conn):
        print(f"ran      {name}")
    results = run_checks(conn)
    for name, failing in results.items():
        print(f"check    {name}: {'ok' if failing == 0 else f'{failing} failing rows'}")
    failed = {name: n for name, n in results.items() if n}
    if failed:
        conn.rollback()
        raise RuntimeError(f"Data quality checks failed: {failed}")
    if write:
        print(f"report   {write_report(conn).name}")
    conn.commit()
    return results


def main() -> int:
    with psycopg.connect(database_url()) as conn:
        try:
            run(conn)
        except RuntimeError as error:
            print(error, file=sys.stderr)
            return 1
        facts = conn.execute("select count(*) from core.fact_virus_tests").fetchone()[0]
        print(f"done     core.fact_virus_tests has {facts} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
