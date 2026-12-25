# Publish the data in Power BI or Tableau

The CSV files in this folder are ready to import.

| File | One row per | Use it for |
|---|---|---|
| `trust_specialty_monthly.csv` | month, trust, specialty | Main table: filters and comparisons |
| `trust_monthly.csv` | month, trust | Trust totals, medians and percentiles |
| `england_monthly.csv` | month | National trend |

## Two rules that keep the numbers right

1. **Never average the percentage columns.** Recalculate them from the counts:
   - Tableau: `SUM([within_18_weeks]) / SUM([waiting])`
   - Power BI: `Within 18 weeks % = DIVIDE(SUM(trust_monthly[within_18_weeks]), SUM(trust_monthly[waiting]))`
2. **Medians and percentiles cannot be added or averaged.** Show them only for a single trust and month.

Trust totals will not equal the England total. The England file leaves out patients commissioned outside England,
and the trust files leave out independent providers.

## Tableau Public (free, gives a public link)

1. Install [Tableau Public](https://public.tableau.com/) and create a free account.
2. Choose **Connect > Text file** and open `trust_monthly.csv`. Check that `month` is a date.
3. Create the calculated field **Within 18 weeks %** with the Tableau formula above. Format it as a percentage.
4. Build three sheets:
   - **Trend:** `month` (continuous, month) on Columns, the new field on Rows, and a constant reference line at 0.92.
   - **Ranking:** `trust_name` on Rows, the new field on Columns, sorted. Filter to the latest month and to
     `waiting` of 5,000 or more.
   - **Year-long waits:** `month` on Columns, `SUM(over_52_weeks)` on Rows.
5. Put them on a dashboard and add a `trust_name` filter that applies to all three sheets.
6. Add the text "Source: NHS England RTT statistics, Open Government Licence v3.0".
7. Choose **File > Save to Tableau Public**. Copy the link from your profile.

## Power BI

The report is already built: see [`powerbi`](../powerbi/README.md). **Publish to web** would give it a public link, but
needs a work or school account.
