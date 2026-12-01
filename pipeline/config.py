import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
SQL_DIR = ROOT / "sql"
CHECKS_DIR = ROOT / "checks"
REPORTS_DIR = ROOT / "reports"

SOURCE_URL = (
    "https://health-infobase.canada.ca/src/data/"
    "respiratory-virus-detections/RVD_WeeklyData.csv"
)

# Columns of the source file, in order. The load fails if the header changes.
SOURCE_COLUMNS = [
    "region", "province", "week", "weekorder", "year",
    "date", "virus", "tests", "detections", "percentpositive",
]


def database_url() -> str:
    return os.environ.get("DATABASE_URL", "postgresql://rvd:rvd@localhost:5433/rvd")
