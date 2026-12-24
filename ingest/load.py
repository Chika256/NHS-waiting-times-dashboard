"""Load downloaded RTT archives into DuckDB as untouched text.

python -m ingest.load              # every archive in <data dir>/raw
python -m ingest.load --sample     # the small committed sample (used by CI)
"""

import argparse
import re
import tempfile
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

import duckdb
import openpyxl

from ingest.config import DB_PATH, RAW_DIR, REFERENCE_DIR, SAMPLE_DIR


def to_parquet(archive: Path, cache: Path) -> Path:
    """Convert one zipped CSV to Parquet, all columns as text. Cached by file name."""
    target = cache / f"{archive.stem}.parquet"
    if target.exists() and target.stat().st_mtime >= archive.stat().st_mtime:
        return target
    partial = target.with_suffix(".part")
    with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(archive) as zipped:
        (member,) = [n for n in zipped.namelist() if n.lower().endswith(".csv")]
        csv_path = zipped.extract(member, tmp)
        with duckdb.connect(config={"threads": 2}) as con:
            con.read_csv(csv_path, header=True, all_varchar=True).project(
                f"*, '{archive.name}' as source_file"
            ).write_parquet(str(partial))
    partial.replace(target)
    return target


def load_extracts(con: duckdb.DuckDBPyConnection, archives: list[Path]) -> None:
    if not archives:
        raise SystemExit("No archives found. Run: python -m ingest.download")
    cache = DB_PATH.parent / "parquet"
    cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        files = [str(p) for p in pool.map(lambda a: to_parquet(a, cache), archives)]
    con.execute("create schema if not exists raw")
    listing = ", ".join("'" + f.replace("'", "''") + "'" for f in files)
    con.execute(
        "create or replace view raw.rtt_extract as "
        f"select * from read_parquet([{listing}], union_by_name = true)"
    )


def load_references(con: duckdb.DuckDBPyConnection) -> None:
    for table in ("trust_successors", "official_england"):
        path = REFERENCE_DIR / f"{table}.csv"
        con.execute(
            f"create or replace table raw.{table} as select * from read_csv(?, header = true)",
            [str(path)],
        )


def as_month(cell: object) -> date | None:
    """Read a month cell; February 2024 is typed as text with a footnote asterisk."""
    if isinstance(cell, datetime):
        return cell.date()
    match = re.search(r"([A-Z][a-z]{2})[a-z]*[ -]?(?:20)?(\d{2})\b", str(cell).strip())
    return datetime.strptime("".join(match.groups()), "%b%y").date() if match else None


def export_official_series(workbook: Path) -> None:
    """Keep the published England series as a CSV, to reconcile our totals against."""
    sheet = openpyxl.load_workbook(workbook, data_only=True, read_only=True).worksheets[0]
    rows = list(sheet.iter_rows(values_only=True))
    # Two header rows: groups, then measures. Both "Median wait" columns exist, so take
    # the first occurrence, which belongs to incomplete pathways.
    head = next(i for i, r in enumerate(rows) if "No. within 18 weeks" in r)
    month_col = next(r.index("Month") for r in rows[: head + 1] if "Month" in r)
    wanted = {
        "median_weeks": "Median wait (weeks)",
        "p92_weeks": "92nd percentile (weeks)",
        "within_18": "No. within 18 weeks",
        "over_52": "No. > 52 weeks",
        "waiting": "Total waiting (mil)",
        "waiting_with_estimates": "Total waiting (mil) with estimates for missing data",
        "pct_within_18_with_estimates": "% within 18 weeks with estimates for missing data",
    }
    columns = {name: rows[head].index(label) for name, label in wanted.items()}
    lines = ["month," + ",".join(columns)]
    for row in rows[head + 1 :]:
        month = as_month(row[month_col])
        if month and month.year >= 2021 and row[columns["within_18"]]:
            # Text such as "52+" (percentile off the scale) becomes a blank.
            cells = (row[i] for i in columns.values())
            values = (str(v) if isinstance(v, (int, float)) else "" for v in cells)
            lines.append(f"{month:%Y-%m-%d}," + ",".join(values))
    target = REFERENCE_DIR / "official_england.csv"
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sample", action="store_true")
    args = parser.parse_args()

    source = SAMPLE_DIR if args.sample else RAW_DIR
    if not args.sample:
        export_official_series(RAW_DIR / "overview_timeseries.xlsx")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH)) as con:
        load_extracts(con, sorted(source.glob("*.zip")))
        load_references(con)
        rows, files = con.execute(
            "select count(*), count(distinct source_file) from raw.rtt_extract"
        ).fetchone()
    print(f"Loaded {rows:,} rows from {files} files into {DB_PATH}")


if __name__ == "__main__":
    main()
