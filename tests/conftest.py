"""Two fixtures: the pipeline rebuilt from the sample, and the committed full results."""

import duckdb
import pytest

from ingest import config, load
from ingest.transform import run_models


@pytest.fixture(scope="session")
def sample(tmp_path_factory):
    """Run ingest and every SQL model on the committed three-month sample."""
    original, load.DB_PATH = load.DB_PATH, tmp_path_factory.mktemp("db") / "sample.duckdb"
    con = duckdb.connect(str(load.DB_PATH))
    load.load_extracts(con, sorted(config.SAMPLE_DIR.glob("*.zip")))
    load.load_references(con)
    run_models(con)
    yield con
    con.close()
    load.DB_PATH = original


@pytest.fixture(scope="session")
def full():
    """The committed 36-month results, plus NHS England's published series."""
    con = duckdb.connect()
    for path in config.PROCESSED_DIR.glob("*.parquet"):
        con.execute(f"create view {path.stem} as select * from '{path.as_posix()}'")
    official = config.REFERENCE_DIR / "official_england.csv"
    con.execute(f"create view official as select * from '{official.as_posix()}'")
    yield con
    con.close()
