"""Write the small aggregated tables used by the dashboard, the notebook and BI tools.

python -m ingest.export
"""

import duckdb

from ingest.config import DB_PATH, EXPORT_DIR, PROCESSED_DIR

MARTS = (
    "england_monthly",
    "specialty_monthly",
    "provider_monthly",
    "trust_specialty_monthly",
    "trust_ranking",
    "specialty_ranking",
    "trusts_not_submitting",
)

BI_MEASURES = """
    waiting, within_18_weeks, waiting - within_18_weeks as over_18_weeks,
    over_52_weeks, over_65_weeks,
    round(pct_within_18, 2) as pct_within_18, round(pct_over_52, 3) as pct_over_52,
    round(median_weeks, 2) as median_weeks, round(p92_weeks, 2) as p92_weeks
"""

# The specialty file has no "All specialties" total row, so sums in a BI tool never double count.
BI_EXPORTS = {
    "trust_specialty_monthly": f"""
        select month, provider_code as trust_code, provider_name as trust_name,
               specialty_name, {BI_MEASURES}
        from mart.trust_specialty_monthly
        order by month, trust_code, specialty_name""",
    "trust_monthly": f"""
        select month, provider_code as trust_code, provider_name as trust_name, {BI_MEASURES}
        from mart.provider_monthly where provider_type = 'NHS trust'
        order by month, trust_code""",
    "england_monthly": f"""
        select month, {BI_MEASURES}, completed_pathways, new_pathways, waiting_with_estimates
        from mart.england_monthly order by month""",
}


def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        for mart in MARTS:
            target = PROCESSED_DIR / f"{mart}.parquet"
            con.table(f"mart.{mart}").write_parquet(str(target), compression="zstd")
        for name, query in BI_EXPORTS.items():
            con.sql(query).write_csv(str(EXPORT_DIR / f"{name}.csv"))
    size = sum(p.stat().st_size for p in PROCESSED_DIR.glob("*.parquet")) / 1e6
    print(f"{len(MARTS)} tables, {size:.1f} MB in {PROCESSED_DIR}")


if __name__ == "__main__":
    main()
