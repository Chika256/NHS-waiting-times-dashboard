"""Download the monthly RTT "Full CSV data file" archives from NHS England.

Links are discovered from the official financial-year pages, because file names carry a
random suffix and change when a month is revised. What was downloaded, with a checksum,
is recorded in data/reference/source_files.csv.

    python -m ingest.download                     # latest 36 published months
    python -m ingest.download --end 2026-10       # 36 months ending October 2026
"""

import argparse
import csv
import hashlib
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime

import requests

from ingest.config import MANIFEST, RAW_DIR, REFERENCE_DIR

INDEX_URL = "https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/"
HEADERS = {"User-Agent": "Mozilla/5.0 (rtt-dashboard ingest script)"}
CSV_LINK = re.compile(r'href="([^"]+/Full-CSV-data-file-([A-Z][a-z]{2})(\d{2})-[^"]+\.zip)"')
OVERVIEW_LINK = re.compile(r'href="([^"]+/RTT-Overview-Timeseries-Including-Estimates[^"]+\.xlsx)"')


def financial_year(month: date) -> str:
    start = month.year if month.month >= 4 else month.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


def previous_month(month: date) -> date:
    return date(month.year - (month.month == 1), (month.month - 2) % 12 + 1, 1)


def month_range(end: date, count: int) -> list[date]:
    months = [end]
    while len(months) < count:
        months.append(previous_month(months[-1]))
    return months[::-1]


def parse_links(html: str) -> dict[date, str]:
    """Map each month to its full-extract URL."""
    return {
        datetime.strptime(f"{mon}{yy}", "%b%y").date(): url
        for url, mon, yy in CSV_LINK.findall(html)
    }


def fetch(url: str) -> requests.Response:
    response = requests.get(url, headers=HEADERS, timeout=120)
    response.raise_for_status()
    return response


def discover(end: date | None, count: int) -> tuple[dict[date, str], str]:
    """Return the wanted month -> URL map and the official overview workbook URL."""
    index = fetch(INDEX_URL).text
    years = sorted(set(re.findall(r"rtt-data-(\d{4}-\d{2})", index)), reverse=True)
    latest_page = fetch(f"{INDEX_URL}rtt-data-{years[0]}/").text
    links = parse_links(latest_page)
    overview = OVERVIEW_LINK.search(latest_page)
    if not links:  # a new financial year page can exist before its first month
        latest_page = fetch(f"{INDEX_URL}rtt-data-{years[1]}/").text
        links = parse_links(latest_page)
        overview = OVERVIEW_LINK.search(latest_page)
    if overview is None:
        raise SystemExit("Official overview time series not found on the latest page")

    wanted = month_range(end or max(links), count)
    for year in sorted({financial_year(m) for m in wanted}):
        links.update(parse_links(fetch(f"{INDEX_URL}rtt-data-{year}/").text))
    missing = [m.isoformat() for m in wanted if m not in links]
    if missing:
        raise SystemExit(f"No full CSV published for: {', '.join(missing)}")
    return {m: links[m] for m in wanted}, overview.group(1)


def download_month(item: tuple[date, str]) -> dict:
    month, url = item
    target = RAW_DIR / f"{month:%Y-%m}__{url.rsplit('/', 1)[1]}"
    if not target.exists():
        for stale in RAW_DIR.glob(f"{month:%Y-%m}__*.zip"):
            stale.unlink()  # superseded by a revised file
        partial = target.with_suffix(".part")
        partial.write_bytes(fetch(url).content)
        partial.replace(target)
    content = target.read_bytes()
    return {
        "month": month.isoformat(),
        "file": target.name,
        "bytes": len(content),
        "sha256": hashlib.sha256(content).hexdigest(),
        "url": url,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--months", type=int, default=36)
    parser.add_argument("--end", help="last month to include, YYYY-MM")
    args = parser.parse_args()
    end = datetime.strptime(args.end, "%Y-%m").date() if args.end else None

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    REFERENCE_DIR.mkdir(parents=True, exist_ok=True)
    links, overview_url = discover(end, args.months)
    (RAW_DIR / "overview_timeseries.xlsx").write_bytes(fetch(overview_url).content)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(download_month, links.items()))

    with MANIFEST.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    total = sum(row["bytes"] for row in rows) / 1e6
    print(f"{len(rows)} months, {rows[0]['month']} to {rows[-1]['month']}, {total:.0f} MB")


if __name__ == "__main__":
    main()
