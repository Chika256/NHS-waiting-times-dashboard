"""Build data/reference/trust_successors.csv from the NHS Organisation Data Service.

Looks up every trust that has left the latest month and records its legal successor, if
the merger happened inside the window. Trusts with no successor have not merged: they
have stopped submitting, or no longer run services in scope.

    python -m ingest.successors    # needs python -m ingest.load first
"""

import csv
from concurrent.futures import ThreadPoolExecutor

import duckdb
import requests

from ingest.config import DB_PATH, REFERENCE_DIR

ODS_URL = "https://directory.spineservices.nhs.uk/ORD/2-0-0/organisations/"
DEPARTED = """
    with months as (
        select "Provider Org Code" as code,
               max(strptime("Period", 'RTT-%B-%Y'))::date as last_month
        from raw.rtt_extract
        where "RTT Part Type" = 'Part_2' and regexp_matches("Provider Org Code", '^[RT]..$')
        group by all
    )
    select code from months where last_month < (select max(last_month) from months)
    order by code
"""


def successor(code: str) -> list[dict]:
    response = requests.get(ODS_URL + code, timeout=30)
    response.raise_for_status()
    organisation = response.json()["Organisation"]
    return [
        {
            "old_code": code,
            "old_name": organisation["Name"],
            "current_code": item["Target"]["OrgId"]["extension"],
            "effective_from": item["Date"][0]["Start"],
        }
        for item in organisation.get("Succs", {}).get("Succ", [])
        if item["Type"] == "Successor"
    ]


def main() -> None:
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        codes = [row[0] for row in con.execute(DEPARTED).fetchall()]
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = [row for found in pool.map(successor, codes) for row in found]
    path = REFERENCE_DIR / "trust_successors.csv"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["old_code", "old_name", "current_code", "effective_from"],
            lineterminator="\n",
        )
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(codes)} trusts left the data, {len(rows)} merged into a successor")


if __name__ == "__main__":
    main()
