# NHS waiting times dashboard

[![CI](https://github.com/Chika256/NHS-waiting-times-dashboard/actions/workflows/ci.yml/badge.svg)](https://github.com/Chika256/NHS-waiting-times-dashboard/actions/workflows/ci.yml)

Three years of NHS England waiting time data, cleaned with SQL, checked against the official figures and
presented in an interactive dashboard.

**[Open the live dashboard](https://nhs-waiting-times-dashboard-chika.streamlit.app/)**

![Dashboard showing the England trend and five headline measures](portfolio/nhs-waiting-times.png)

## Key findings

November 2023 to October 2026. Charts and caveats are in [FINDINGS.md](FINDINGS.md).

1. The share of patients waiting 18 weeks or less rose from 58.3% to 65.8%. The standard is 92%.
2. Waits of more than a year fell by 68%, to 114,120, but have risen 23% since March 2026.
3. The reported waiting list fell 7.0%. With NHS England's estimates for trusts that did not submit data, it
   fell only 2.9%.
4. Only 1 of 129 NHS trusts with 5,000 or more people waiting met the 92% standard in October 2026.
5. Oral surgery has the lowest share within 18 weeks of any specialty, at 55%.

## What it does

- Downloads 36 monthly files from NHS England and records a checksum for each one.
- Loads 6.6 million rows into DuckDB and transforms them in four SQL stages.
- Calculates the median and 92nd percentile wait, the share within 18 weeks, 52+ week waits, month-on-month
  change, and rankings of trusts and specialties.
- Follows merged trusts under one code, and shows which trusts stopped submitting data.
- Filters by trust, specialty and measure in a Streamlit dashboard.
- Presents the same results in a three-page Power BI report.
- Exports tidy CSV files for any other BI tool.

## How it works

```mermaid
flowchart LR
    A[NHS England<br/>36 monthly ZIP files] --> B[Python ingest]
    O[NHS organisation<br/>directory] --> B
    B --> C[(DuckDB raw)]
    C --> D[Staging<br/>types and codes]
    D --> E[Cleaned<br/>merged trusts, week bands]
    E --> F[Metrics<br/>and marts]
    F --> G[Streamlit dashboard]
    F --> H[Notebook and findings]
    F --> I[CSV exports] --> J[Power BI report]
    P[Published England series] --> T{{Tests}}
    F --> T
```

| Stage | File | Purpose |
|---|---|---|
| Raw | `ingest/load.py` | Source files, unchanged, as text |
| Staging | `sql/01_staging.sql` | Fix types, trim codes, treat blank week bands as zero |
| Cleaned | `sql/02_cleaned.sql` | Map merged trusts, tidy names, turn 105 week columns into rows |
| Metrics | `sql/03_metrics.sql` | Every measure defined once, for England, trusts and specialties |
| Marts | `sql/04_marts.sql` | Tables for the dashboard, rankings and exports |

## Power BI report

The [`powerbi`](powerbi/README.md) folder holds the report as a `.pbix` file and as a text-based Power BI project.

| England | Compare trusts | One trust |
|---|---|---|
| [![England page](docs/powerbi/england.png)](docs/powerbi/england.png) | [![Compare trusts page](docs/powerbi/trusts.png)](docs/powerbi/trusts.png) | [![One trust page](docs/powerbi/one-trust.png)](docs/powerbi/one-trust.png) |

To explore it, [download the `.pbix` file](https://github.com/Chika256/NHS-waiting-times-dashboard/raw/main/powerbi/nhs-waiting-times.pbix)
and open it in Power BI Desktop, which is free on Windows.

## Run it

The dashboard only needs the small tables already in this repository:

```bash
pip install -r requirements.txt
streamlit run app.py
```

To rebuild everything from the source files (about 130 MB to download):

```bash
pip install -r requirements-dev.txt
python -m ingest.download --end 2026-10   # leave out --end for the latest 36 months
python -m ingest.load
python -m ingest.transform
python -m ingest.export
python -m analysis.build_findings
```

Set `RTT_DATA_DIR` to keep the downloads and database outside the project folder. If you move to newer months,
run `python -m ingest.successors` and then `python -m ingest.load` again before the transform, to pick up new
trust mergers.

## Tests

```bash
pytest
ruff check .
```

CI runs both on every push. The tests check that:

- England totals, 18-week counts and 52-week counts equal NHS England's published figures in all 36 months,
  and that the median and 92nd percentile agree to six decimal places
- there are 36 consecutive months, with the expected number of rows and no duplicate keys
- percentages stay between 0 and 100, and specialties add up to their totals
- the full pipeline runs on a small sample of real rows
- the dashboard opens and responds to its filters
- the Power BI model only loads columns that the CSV exports contain

## Tech stack

Python, SQL, DuckDB, pandas, Streamlit, Power BI, DAX, Plotly, Matplotlib, Jupyter, pytest, Ruff, GitHub Actions

## Data sources

| Data | Source | Licence |
|---|---|---|
| RTT waiting times, full monthly extracts and England time series | [NHS England](https://www.england.nhs.uk/statistics/statistical-work-areas/rtt-waiting-times/) | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) |
| Trust mergers | [NHS Organisation Data Service](https://digital.nhs.uk/services/organisation-data-service) | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) |

Contains public sector information licensed under the Open Government Licence v3.0. Every file used is listed in
[source_files.csv](data/reference/source_files.csv), and every column is described in the
[data dictionary](data/DATA_DICTIONARY.md). This is an independent project, not an NHS product.

## What I would do next

- Add ONS population estimates to show waiting rates per 1,000 people for each region.
- Add each trust's type, so that specialist and general hospitals are compared with their peers.
- Refresh the data automatically each month when NHS England publishes.

## Licence

Code: [MIT](LICENSE). Data: Open Government Licence v3.0.
