---
title: "NHS Waiting Times Dashboard"
summary: "Three years of NHS England waiting time data, cleaned with SQL, checked against official figures and shown in an interactive dashboard."
stack: ["Python", "SQL", "DuckDB", "pandas", "Streamlit", "Power BI", "Plotly", "pytest", "GitHub Actions"]
highlight: "Showed that more than half of the reported 7.0% fall in the NHS waiting list was missing data, not shorter queues"
repo: "https://github.com/Chika256/NHS-waiting-times-dashboard"
demo: "https://nhs-waiting-times-dashboard-chika.streamlit.app/"
privateCode: false
image: "../../assets/projects/nhs-waiting-times.png"
imageAlt: "The NHS waiting times dashboard: filters, five headline measures and a line chart of patients within 18 weeks against the 92% standard."
featured: false
order: 10
category: "data"
---

## Problem

NHS England publishes waiting times every month, but each file has 121 columns and about 180,000 rows. Trusts merge, some stop sending data, and the rules changed part way through. A manager who wants to know whether waits are improving can easily draw the wrong conclusion.

## What I built

A pipeline and dashboard covering 36 months, from November 2023 to October 2026.

- A Python script downloads the official files and records a checksum for each one.
- Staged SQL models in DuckDB turn 6.6 million raw rows into tables for England, trusts and specialties.
- A Streamlit dashboard filters by trust, specialty and measure.
- A one-page findings report explains five results in plain English.
- A three-page Power BI report uses a star schema and DAX measures to compare England, trusts and specialties.

## Architecture

```mermaid
flowchart LR
    A[NHS England files] --> B[Python ingest]
    B --> C[(DuckDB)]
    C --> D[SQL: staging, cleaned, metrics, marts]
    D --> E[Streamlit dashboard]
    D --> F[Findings report]
    D --> G[CSV exports] --> I[Power BI report]
    D --> H{{Tests against published figures}}
```

## Power BI report

The report answers three questions: is England improving, where are waits longest, and how is one trust doing? Each month is a snapshot of the same waiting list, so the DAX measures use the latest month instead of adding months together. They also recalculate percentages from the counts.

![Power BI page for England, with four headline figures and three trend charts](../docs/powerbi/england.png)

![Power BI page ranking NHS trusts by the share of patients waiting 18 weeks or less, with a table of figures](../docs/powerbi/trusts.png)

![Power BI page for one trust, comparing its trend with England and ranking its specialties](../docs/powerbi/one-trust.png)

[Download the Power BI file](https://github.com/Chika256/NHS-waiting-times-dashboard/raw/main/powerbi/nhs-waiting-times.pbix) to explore it in Power BI Desktop.

## Hardest part

Working out which changes were real. The reported waiting list fell by 7.0%, which looks like good news. But when a trust disappears from the data, it may have merged or it may have stopped submitting. I used the NHS organisation directory to tell the two apart: six trusts had merged, and six hospital trusts had stopped sending data. With NHS England's estimates for the missing trusts added back, the fall was only 2.9%.

## Results

- England totals, 18-week counts and 52-week counts match the published figures exactly in all 36 months.
- The share of patients waiting 18 weeks or less rose from 58.3% to 65.8%, against a 92% standard.
- Waits of more than a year fell by 68%, but have risen 23% since March 2026.
- Only 1 of 129 NHS trusts with 5,000 or more people waiting met the standard in October 2026.

## What I would do next

- Add population estimates to show waiting rates per 1,000 people.
- Group trusts by type, so specialist hospitals are compared with their peers.
- Refresh the data automatically when NHS England publishes a new month.
