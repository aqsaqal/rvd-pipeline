"""End-to-end tests against a real PostgreSQL database, using small hand-written snapshots."""
import pytest

from pipeline.config import SOURCE_COLUMNS
from pipeline.extract import save_snapshot, validate
from pipeline.run import run

HEADER = ",".join(SOURCE_COLUMNS)


def row(geography, week, date, virus, tests, detections, region=None):
    percent = "N/A" if tests == "N/A" else f"{round(100 * detections / tests, 1)}"
    return f"{region or geography},{geography},{week},1,2026,{date},{virus},{tests},{detections},{percent}"


def write(raw_dir, name, rows):
    raw_dir.mkdir(exist_ok=True)
    (raw_dir / name).write_text("\n".join([HEADER, *rows]) + "\n", encoding="utf-8")


def week(date, week_no, bc_tests, bc_detections):
    """One week for Canada and its six regions, RSV only. Canada is the sum of the regions."""
    regions = ["Atlantic", "Prairies", "Territories", "Ontario", "Quebec"]
    rows = [row(name, week_no, date, "RSV", 100, 5) for name in regions]
    rows.append(row("British Columbia", week_no, date, "RSV", bc_tests, bc_detections))
    rows.append(row("Canada", week_no, date, "RSV", 500 + bc_tests, 25 + bc_detections))
    return rows


def count(conn, table):
    return conn.execute(f"select count(*) from {table}").fetchone()[0]


def bc(conn, date):
    return conn.execute(
        "select tests, detections, pct_positive, was_revised from marts.weekly_positivity "
        "where geography = 'British Columbia' and week_end_date = %s", (date,)
    ).fetchone()


def test_history_outlives_the_source_window(conn, tmp_path):
    raw = tmp_path / "raw"
    write(raw, "2026-09-08.csv", week("2026-09-05", 35, 200, 10) + week("2026-09-12", 36, 200, 20))
    # the next snapshot has dropped week 35 and added week 37
    write(raw, "2026-09-22.csv", week("2026-09-12", 36, 200, 20) + week("2026-09-19", 37, 200, 30))

    run(conn, raw_dir=raw, write=False)

    assert count(conn, "core.dim_week") == 3
    assert bc(conn, "2026-09-05")[:3] == (200, 10, 5.0)


def test_newest_snapshot_wins_and_revision_is_recorded(conn, tmp_path):
    raw = tmp_path / "raw"
    write(raw, "2026-09-08.csv", week("2026-09-05", 35, 200, 10))
    run(conn, raw_dir=raw, write=False)
    assert bc(conn, "2026-09-05") == (200, 10, 5.0, False)

    # a week later the source corrects week 35
    write(raw, "2026-09-15.csv", week("2026-09-05", 35, 220, 22) + week("2026-09-12", 36, 200, 20))
    run(conn, raw_dir=raw, write=False)

    assert bc(conn, "2026-09-05") == (220, 22, 10.0, True)
    assert bc(conn, "2026-09-12") == (200, 20, 10.0, False)


def test_rerun_changes_nothing(conn, tmp_path):
    raw = tmp_path / "raw"
    write(raw, "2026-09-08.csv", week("2026-09-05", 35, 200, 10))
    run(conn, raw_dir=raw, write=False)
    before = conn.execute("select * from core.fact_virus_tests order by 1, 2, 3").fetchall()

    run(conn, raw_dir=raw, write=False)

    assert conn.execute("select * from core.fact_virus_tests order by 1, 2, 3").fetchall() == before
    assert count(conn, "raw.rvd_weekly") == 7


def test_not_reported_becomes_null(conn, tmp_path):
    raw = tmp_path / "raw"
    rows = week("2026-09-05", 35, 200, 10)
    rows[2] = row("Territories", 35, "2026-09-05", "RSV", "N/A", "N/A")
    write(raw, "2026-09-08.csv", rows)

    run(conn, raw_dir=raw, write=False)

    assert conn.execute(
        "select tests, detections, pct_positive from marts.weekly_positivity where geography = 'Territories'"
    ).fetchone() == (None, None, None)


def test_trend_compares_with_previous_week(conn, tmp_path):
    raw = tmp_path / "raw"
    write(raw, "2026-09-15.csv", week("2026-09-05", 35, 200, 10) + week("2026-09-12", 36, 200, 20))

    run(conn, raw_dir=raw, write=False)

    assert conn.execute(
        "select pct_positive, pct_positive_change, pct_positive_4wk_avg from marts.latest_week_by_geography "
        "where geography = 'British Columbia'"
    ).fetchone() == (10.0, 5.0, 7.5)


def test_bad_data_fails_and_is_rolled_back(conn, tmp_path):
    raw = tmp_path / "raw"
    write(raw, "2026-09-08.csv", week("2026-09-05", 35, 200, 10))
    run(conn, raw_dir=raw, write=False)

    # more detections than tests, and Canada no longer adds up
    write(raw, "2026-09-15.csv", week("2026-09-12", 36, 200, 20) + [row("British Columbia", 37, "2026-09-19", "RSV", 10, 50)])
    with pytest.raises(RuntimeError, match="03_detections_not_above_tests"):
        run(conn, raw_dir=raw, write=False)

    # the failed run left the previous good state in place
    assert count(conn, "core.dim_week") == 1


def test_gap_in_weeks_is_caught(conn, tmp_path):
    raw = tmp_path / "raw"
    write(raw, "2026-09-22.csv", week("2026-09-05", 35, 200, 10) + week("2026-09-19", 37, 200, 30))
    with pytest.raises(RuntimeError, match="08_no_gaps_in_weeks"):
        run(conn, raw_dir=raw, write=False)


def test_extract_rejects_changed_header():
    with pytest.raises(ValueError, match="Unexpected header"):
        validate(b"region,province,week\nA,B,1\n")


def test_extract_skips_unchanged_file(tmp_path):
    import datetime as dt

    content = (HEADER + "\n" + row("Canada", 35, "2026-09-05", "RSV", 100, 5) + "\n").encode()
    assert save_snapshot(content, dt.date(2026, 9, 8), tmp_path).name == "2026-09-08.csv"
    assert save_snapshot(content, dt.date(2026, 9, 15), tmp_path) is None
    assert len(list(tmp_path.glob("*.csv"))) == 1
