"""Checks on the full 36-month results that the dashboard serves."""

import pytest

MONTHLY = {
    "england_monthly": "month",
    "specialty_monthly": "month, specialty_code",
    "provider_monthly": "month, provider_code",
    "trust_specialty_monthly": "month, provider_code, specialty_code",
}
# Rows expected in every month: (lowest, highest). A half-loaded file falls outside.
ROWS_PER_MONTH = {
    "england_monthly": (1, 1),
    "specialty_monthly": (23, 23),
    "provider_monthly": (420, 560),
    "trust_specialty_monthly": (2000, 3000),
}


def scalar(con, query):
    return con.execute(query).fetchone()[0]


@pytest.mark.parametrize("table", MONTHLY)
def test_36_consecutive_months(full, table):
    count, span = full.execute(
        f"select count(distinct month), datediff('month', min(month), max(month)) from {table}"
    ).fetchone()
    assert (count, span) == (36, 35)


@pytest.mark.parametrize("table", MONTHLY)
def test_row_count_per_month(full, table):
    low, high = full.execute(
        f"select min(n), max(n) from (select count(*) n from {table} group by month)"
    ).fetchone()
    expected_low, expected_high = ROWS_PER_MONTH[table]
    assert expected_low <= low <= high <= expected_high


@pytest.mark.parametrize(("table", "key"), MONTHLY.items())
def test_no_duplicate_keys(full, table, key):
    assert scalar(full, f"select count(*) - count(distinct ({key})) from {table}") == 0


@pytest.mark.parametrize("table", MONTHLY)
def test_measures_are_in_range(full, table):
    bad = scalar(
        full,
        f"""select count(*) from {table}
        where not coalesce(
            pct_within_18 between 0 and 100 and pct_over_52 between 0 and 100
            and waiting > 0 and within_18_weeks + over_52_weeks <= waiting
            and over_65_weeks <= over_52_weeks
            and median_weeks between 0 and p92_weeks and p92_weeks <= 104, false)""",
    )
    assert bad == 0


def test_england_matches_published_figures(full):
    """Our totals must equal NHS England's own time series, month by month."""
    months, *gaps = full.execute(
        """select count(*), max(abs(e.waiting - o.waiting)),
                  max(abs(e.within_18_weeks - o.within_18)),
                  max(abs(e.over_52_weeks - o.over_52)),
                  max(abs(e.median_weeks - o.median_weeks)),
                  max(abs(e.p92_weeks - o.p92_weeks))
           from england_monthly e join official o using (month)"""
    ).fetchone()
    assert months == 36
    assert gaps[:3] == [0, 0, 0]
    assert max(gaps[3:]) < 1e-6


def test_specialties_add_up_to_england(full):
    assert (
        scalar(
            full,
            """select max(abs(s.waiting - e.waiting)) from england_monthly e
        join (select month, sum(waiting) as waiting from specialty_monthly group by month) s
        using (month)""",
        )
        == 0
    )


def test_trust_specialties_add_up_to_trust_total(full):
    trusts, gap = full.execute(
        """select count(*), max(abs(p.waiting - coalesce(s.waiting, 0)))
        from provider_monthly p
        left join (
            select month, provider_code, sum(waiting) as waiting
            from trust_specialty_monthly group by month, provider_code
        ) s using (month, provider_code)
        where p.provider_type = 'NHS trust'"""
    ).fetchone()
    assert trusts > 0
    assert gap == 0
