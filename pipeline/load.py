"""Load snapshot files into raw.rvd_weekly, one batch per file."""
import csv
import datetime as dt
from pathlib import Path

import psycopg

from .config import RAW_DIR, SOURCE_COLUMNS


def load_snapshot(conn: psycopg.Connection, path: Path) -> int:
    """Load one file. Loading the same file again replaces its rows, so reruns are safe."""
    snapshot_date = dt.date.fromisoformat(path.stem)
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        if header != SOURCE_COLUMNS:
            raise ValueError(f"{path.name}: unexpected header {header}")
        rows = [(path.name, snapshot_date, line_no, *row) for line_no, row in enumerate(reader, start=2)]

    with conn.cursor() as cur:
        cur.execute("delete from raw.rvd_weekly where source_file = %s", (path.name,))
        columns = "source_file, snapshot_date, line_no, " + ", ".join(SOURCE_COLUMNS)
        with cur.copy(f"copy raw.rvd_weekly ({columns}) from stdin") as copy:
            for row in rows:
                copy.write_row(row)
    return len(rows)


def load_all(conn: psycopg.Connection, raw_dir: Path = RAW_DIR) -> dict[str, int]:
    return {path.name: load_snapshot(conn, path) for path in sorted(raw_dir.glob("*.csv"))}
