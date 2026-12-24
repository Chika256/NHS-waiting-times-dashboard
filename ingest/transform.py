"""Run the staged SQL models in order: staging, cleaned, metrics, marts.

python -m ingest.transform
"""

import duckdb

from ingest.config import DB_PATH, SQL_DIR


def run_models(con: duckdb.DuckDBPyConnection) -> None:
    for path in sorted(SQL_DIR.glob("*.sql")):
        con.execute(path.read_text(encoding="utf-8"))
        print(f"ran {path.name}")


if __name__ == "__main__":
    with duckdb.connect(str(DB_PATH)) as connection:
        run_models(connection)
