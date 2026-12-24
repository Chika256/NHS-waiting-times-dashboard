"""Paths shared by the ingest scripts, the tests and the exports."""

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Set RTT_DATA_DIR to keep the ~140 MB of downloads and the database elsewhere.
DATA_DIR = Path(os.environ.get("RTT_DATA_DIR", ROOT / "data"))
RAW_DIR = DATA_DIR / "raw"
DB_PATH = DATA_DIR / "rtt.duckdb"

SQL_DIR = ROOT / "sql"
SAMPLE_DIR = ROOT / "data" / "sample"
REFERENCE_DIR = ROOT / "data" / "reference"
PROCESSED_DIR = ROOT / "data" / "processed"
EXPORT_DIR = ROOT / "export"
MANIFEST = REFERENCE_DIR / "source_files.csv"
