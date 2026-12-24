"""Cut the small sample that is committed and used by CI.

Three consecutive months and four providers, unedited rows from the real files. The
months cover the merger of North Middlesex (RAP) into Royal Free London (RAL).

    python -m ingest.make_sample
"""

import zipfile

import duckdb

from ingest.config import RAW_DIR, SAMPLE_DIR

MONTHS = ("2024-11", "2024-12", "2025-01")
PROVIDERS = ("RAP", "RAL", "RP6", "NT204")


def main() -> None:
    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    for month in MONTHS:
        (archive,) = RAW_DIR.glob(f"{month}__*.zip")
        with zipfile.ZipFile(archive) as source:
            source.extractall(SAMPLE_DIR)
            (member,) = source.namelist()
        full, cut = SAMPLE_DIR / member, SAMPLE_DIR / f"{month}__sample.csv"
        duckdb.read_csv(str(full), header=True, all_varchar=True).filter(
            f'"Provider Org Code" in {PROVIDERS}'
        ).write_csv(str(cut))
        with zipfile.ZipFile(cut.with_suffix(".zip"), "w", zipfile.ZIP_DEFLATED) as target:
            target.write(cut, cut.name)
        full.unlink()
        cut.unlink()


if __name__ == "__main__":
    main()
