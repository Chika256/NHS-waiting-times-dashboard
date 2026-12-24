-- One metrics table for four scopes, so every measure is defined exactly once.
-- England and specialty use England-commissioned pathways, as in the published totals.
-- Trust scopes include every patient the trust is responsible for.
create schema if not exists mart;

create or replace table cln.scoped_bands as
select 'england' as scope, month, 'ENG' as provider_code, specialty_code, week, sum(patients) as patients
from cln.waiting_bands where is_england and specialty_code = 'C_999' group by all
union all
select 'specialty', month, 'ENG', specialty_code, week, sum(patients)
from cln.waiting_bands where is_england and specialty_code <> 'C_999' group by all
union all
select case when specialty_code = 'C_999' then 'provider' else 'provider_specialty' end,
       month, provider_code, specialty_code, week, sum(patients)
from cln.waiting_bands group by all;

create or replace table cln.metrics as
with running as (
    select *,
           sum(patients) over w - patients as before_band,
           sum(patients) over (partition by scope, month, provider_code, specialty_code) as total
    from cln.scoped_bands
    window w as (partition by scope, month, provider_code, specialty_code order by week)
),
measures as (
    select
        scope, month, provider_code, specialty_code,
        max(total)::bigint                                         as waiting,
        coalesce(sum(patients) filter (week < 18), 0)::bigint      as within_18_weeks,
        coalesce(sum(patients) filter (week >= 52), 0)::bigint     as over_52_weeks,
        coalesce(sum(patients) filter (week >= 65), 0)::bigint     as over_65_weeks,
        -- Percentiles are interpolated inside the week band, the method NHS England uses.
        -- A percentile in the open-ended last band is reported as 104.
        min(least(week + (0.50 * total - before_band) / patients, 104))
            filter (0.50 * total > before_band and 0.50 * total <= before_band + patients)        as median_weeks,
        min(least(week + (0.92 * total - before_band) / patients, 104))
            filter (0.92 * total > before_band and 0.92 * total <= before_band + patients)        as p92_weeks
    from running
    group by scope, month, provider_code, specialty_code
)
select *,
       100.0 * within_18_weeks / waiting as pct_within_18,
       100.0 * over_52_weeks / waiting   as pct_over_52,
       100.0 * within_18_weeks / waiting >= 92 as meets_standard
from measures;

-- Month-on-month change compares with the previous calendar month only, so a gap in a
-- trust's submissions gives a blank rather than a misleading jump.
create or replace table cln.metrics_with_change as
select cur.*,
       cur.waiting - prev.waiting             as waiting_change,
       cur.pct_within_18 - prev.pct_within_18 as pct_within_18_change
from cln.metrics cur
left join cln.metrics prev
  on  prev.scope = cur.scope and prev.provider_code = cur.provider_code
  and prev.specialty_code = cur.specialty_code
  and prev.month = (cur.month - interval 1 month)::date;
