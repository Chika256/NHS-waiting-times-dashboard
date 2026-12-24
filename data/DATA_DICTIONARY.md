# Data dictionary

## Folders

| Folder | Contents | In Git |
|---|---|---|
| `raw/` | 36 monthly ZIP files as published (about 130 MB) | No |
| `parquet/` | The same rows, converted to load faster | No |
| `sample/` | Unedited rows for 4 providers and 3 months, used by the tests | Yes |
| `reference/` | Source file list, trust mergers, published England series | Yes |
| `processed/` | Aggregated tables used by the dashboard | Yes |

## Source columns (NHS England full extract)

| Column | Meaning |
|---|---|
| `Period` | Month, as `RTT-October-2026`. Figures are the position at the end of the month |
| `Provider Org Code`, `Provider Org Name` | The trust or company responsible for the patient |
| `Commissioner Org Code` | The body paying for care. `NONC` means commissioned outside England |
| `RTT Part Type` | `Part_1A` treated, admitted. `Part_1B` completed, not admitted. `Part_2` still waiting. `Part_2A` still waiting, with a decision to admit. `Part_3` new pathways |
| `Treatment Function Code`, `Name` | Specialty. `C_999` is the total of all specialties |
| `Gt 00 To 01 Weeks SUM 1` to `Gt 104 Weeks SUM 1` | Patients in each week band. The last band has no upper limit |
| `Total All` | All patients in the row, including those with an unknown start date |

The dashboard uses `Part_2`. Parts 1A, 1B and 3 supply the national activity columns.

## Processed columns

| Column | Meaning |
|---|---|
| `month` | First day of the month |
| `provider_code`, `provider_name` | Trust, under its current code if it has merged |
| `provider_type` | `NHS trust` or `Independent or other` |
| `specialty_code`, `specialty_name` | Specialty |
| `waiting` | Pathways still waiting at the end of the month |
| `within_18_weeks`, `pct_within_18` | Waiting 18 weeks or less: count, and share of `waiting` |
| `over_52_weeks`, `pct_over_52` | Waiting more than 52 weeks: count, and share of `waiting` |
| `over_65_weeks` | Waiting more than 65 weeks |
| `median_weeks`, `p92_weeks` | Median and 92nd percentile wait, interpolated within the week band. Capped at 104 |
| `meets_standard` | True when `pct_within_18` is 92 or more |
| `waiting_change`, `pct_within_18_change` | Change from the previous month. Blank if that month is missing |
| `pct_within_18_change_12m` | Change from the same month a year earlier, in percentage points |
| `completed_pathways`, `new_pathways` | England only: pathways finished and started in the month |
| `waiting_with_estimates` | England only: NHS England's total including estimates for missing trusts |

## Known quirks

- February 2024 is typed as `* Feb-24` in the published time series, not as a date. The asterisk marks the change
  to community services reporting.
- Merged trusts keep their old code in old files. `reference/trust_successors.csv` maps them.
- Some trusts are missing for some months. Rows are absent, not zero.
