"""Rebuild the pipeline from the sample and check the transformation logic."""

from datetime import date, datetime

import pytest

from ingest.download import financial_year, month_range, parse_links
from ingest.load import as_month


def test_sample_months_are_parsed(sample):
    months = [row[0] for row in sample.execute("select month from cln.months").fetchall()]
    assert months == [date(2024, 11, 1), date(2024, 12, 1), date(2025, 1, 1)]


def test_no_patients_lost_between_raw_and_marts(sample):
    raw = sample.execute(
        """select sum("Total All"::bigint) from raw.rtt_extract
        where "RTT Part Type" = 'Part_2' and "Treatment Function Code" = 'C_999'"""
    ).fetchone()
    assert sample.execute("select sum(waiting) from mart.provider_monthly").fetchone() == raw


def test_merged_trust_is_reported_under_its_successor(sample):
    rows = sample.execute(
        "select provider_code, count(*) from mart.provider_monthly "
        "where provider_code in ('RAP', 'RAL') group by provider_code"
    ).fetchall()
    assert rows == [("RAL", 3)]


def test_percentiles_match_an_independent_calculation(sample):
    bands = dict(
        sample.execute(
            """select week, sum(patients)::bigint from cln.waiting_bands
            where provider_code = 'RAL' and specialty_code = 'C_999'
              and month = '2025-01-01' group by week"""
        ).fetchall()
    )
    # Spread each band's patients evenly over its week and read the percentile off.
    waits = sorted(
        week + (position + 1) / count for week, count in bands.items() for position in range(count)
    )
    median, p92 = sample.execute(
        "select median_weeks, p92_weeks from mart.provider_monthly "
        "where provider_code = 'RAL' and month = '2025-01-01'"
    ).fetchone()
    assert median == pytest.approx(waits[round(0.50 * len(waits)) - 1], abs=0.01)
    assert p92 == pytest.approx(waits[round(0.92 * len(waits)) - 1], abs=0.01)


def test_first_month_has_no_change_value(sample):
    changes = sample.execute(
        "select waiting_change from mart.provider_monthly "
        "where provider_code = 'RAL' order by month"
    ).fetchall()
    assert changes[0] == (None,)
    assert all(value is not None for (value,) in changes[1:])


def test_month_range_crosses_years():
    assert month_range(date(2025, 1, 1), 3) == [
        date(2024, 11, 1),
        date(2024, 12, 1),
        date(2025, 1, 1),
    ]


@pytest.mark.parametrize(
    ("month", "year"), [(date(2026, 3, 1), "2025-26"), (date(2026, 4, 1), "2026-27")]
)
def test_financial_year(month, year):
    assert financial_year(month) == year


def test_parse_links_reads_month_from_file_name():
    url = "https://example.org/2026/02/Full-CSV-data-file-Sep25-ZIP-4M-revised.zip"
    assert parse_links(f'<a href="{url}">') == {date(2025, 9, 1): url}


@pytest.mark.parametrize(
    ("cell", "expected"),
    [
        (datetime(2024, 3, 1), date(2024, 3, 1)),
        ("* Feb-24", date(2024, 2, 1)),
        (None, None),
        ("Notes:", None),
    ],
)
def test_as_month(cell, expected):
    assert as_month(cell) == expected
