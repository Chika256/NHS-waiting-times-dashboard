# Power BI report

Three pages built on the CSV files in [`export`](../export).

| Page | Question it answers |
|---|---|
| England | Are waiting times improving? |
| Compare trusts | Where are waits longest, for any month and specialty? |
| One trust | How is one trust doing against England and the 92% standard? |

![England page](../docs/powerbi/england.png)
![Compare trusts page](../docs/powerbi/trusts.png)
![One trust page](../docs/powerbi/one-trust.png)

## Open it

- **`nhs-waiting-times.pbix`** has the data inside. Open it in Power BI Desktop.
- **`NHS waiting times.pbip`** is the same report as text files, so changes can be reviewed in Git. It has no data
  until you choose **Refresh**. If Power BI asks how to connect, choose **Anonymous**: the CSV files are public.

The `ExportUrl` parameter holds the address of the CSV files.

## Data model

A star schema with three shared dimensions.

```mermaid
flowchart LR
    C[Calendar] --> W[Waiting list<br/>month, trust, specialty]
    T[Trust] --> W
    S[Specialty] --> W
    C --> P[Trust percentiles<br/>month, trust]
    T --> P
    C --> E[England<br/>month]
```

## Decisions in the measures

- **Counts never add up across months.** Each month is a snapshot of the same waiting list, so every count uses the
  latest month selected.
- **Percentages are recalculated from counts**, never averaged.
- **Medians appear only for a single trust**, because a median cannot be added or averaged.
- **Small lists are left out of the ranking**: under 5,000 people, or under 500 when a specialty is chosen.

England and trust totals differ. The England figures leave out patients commissioned outside England, and the trust
figures leave out independent providers.

Source: NHS England RTT statistics. Contains public sector information licensed under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
