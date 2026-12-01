"""Download the current source file and keep it as a dated snapshot.

The source only publishes a rolling window of recent weeks, so each weekly
snapshot is kept in data/raw/. The warehouse history is rebuilt from them.
"""
import csv
import datetime as dt
import io
import sys
import urllib.request
from pathlib import Path

from .config import RAW_DIR, SOURCE_COLUMNS, SOURCE_URL


def download(url: str = SOURCE_URL) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "rvd-pipeline"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def validate(content: bytes) -> int:
    """Return the number of data rows, or raise if the file is not what we expect."""
    reader = csv.reader(io.StringIO(content.decode("utf-8-sig")))
    header = next(reader, None)
    if header != SOURCE_COLUMNS:
        raise ValueError(f"Unexpected header: {header}")
    rows = sum(1 for _ in reader)
    if rows == 0:
        raise ValueError("Source file has no data rows")
    return rows


def save_snapshot(content: bytes, day: dt.date, raw_dir: Path = RAW_DIR) -> Path | None:
    """Write the snapshot. Return None if it is identical to the newest one we have."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(raw_dir.glob("*.csv"))
    if existing and existing[-1].read_bytes() == content:
        return None
    path = raw_dir / f"{day.isoformat()}.csv"
    path.write_bytes(content)
    return path


def main() -> int:
    content = download()
    rows = validate(content)
    path = save_snapshot(content, dt.date.today())
    if path is None:
        print(f"Source unchanged since the last snapshot ({rows} rows). Nothing saved.")
    else:
        print(f"Saved {path.name} ({rows} rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
