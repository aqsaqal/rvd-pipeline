"""Write a small Markdown report of the latest week in British Columbia."""
from pathlib import Path

import psycopg

from .config import REPORTS_DIR

QUERY = """
select virus_name, week_end_date, tests, detections, pct_positive,
       pct_positive_change, pct_positive_4wk_avg
from marts.latest_week_by_geography
where geography = 'British Columbia'
order by pct_positive desc nulls last, virus_name
"""


def fmt(value, suffix=""):
    return "n/a" if value is None else f"{value}{suffix}"


def write_report(conn: psycopg.Connection, reports_dir: Path = REPORTS_DIR) -> Path:
    rows = conn.execute(QUERY).fetchall()
    weeks = conn.execute("select count(*), min(week_end_date), max(week_end_date) from core.dim_week").fetchone()
    lines = ["# British Columbia: latest week", ""]
    if rows:
        lines += [f"Week ending {rows[0][1]}. History in the warehouse: {weeks[0]} weeks ({weeks[1]} to {weeks[2]}).", ""]
    lines += ["| Virus | Tests | Detections | % positive | Change vs previous week | 4-week average |",
              "|---|---:|---:|---:|---:|---:|"]
    for name, _, tests, detections, pct, change, avg in rows:
        sign = "" if change is None or change < 0 else "+"
        lines.append(f"| {name} | {tests} | {detections} | {fmt(pct, '%')} | {sign}{fmt(change)} | {fmt(avg, '%')} |")
    lines += ["", "Source: Public Health Agency of Canada, Respiratory Virus Detection Surveillance.", ""]
    reports_dir.mkdir(parents=True, exist_ok=True)
    path = reports_dir / "bc_latest.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path
