-- Analysis tables read by the dashboard, the notebook and the BI export.
create or replace table mart.england_monthly as
select m.* exclude (scope, provider_code, specialty_code),
       a.completed_pathways, a.new_pathways,
       o.waiting_with_estimates::bigint                  as waiting_with_estimates,
       100 * o.pct_within_18_with_estimates              as pct_within_18_with_estimates
from cln.metrics_with_change m
join cln.activity a using (month)
left join raw.official_england o using (month)
where m.scope = 'england'
order by month;

create or replace table mart.specialty_monthly as
select s.specialty_name, m.* exclude (scope, provider_code)
from cln.metrics_with_change m join cln.specialties s using (specialty_code)
where m.scope = 'specialty'
order by specialty_name, month;

create or replace table mart.provider_monthly as
select p.provider_name, p.provider_type, m.* exclude (scope, specialty_code)
from cln.metrics_with_change m join cln.providers p using (provider_code)
where m.scope = 'provider'
order by provider_name, provider_code, month;

create or replace table mart.trust_specialty_monthly as
select p.provider_name, s.specialty_name, m.* exclude (scope)
from cln.metrics_with_change m
join cln.providers p using (provider_code)
join cln.specialties s using (specialty_code)
where m.scope = 'provider_specialty' and p.provider_type = 'NHS trust'
order by provider_name, specialty_name, month;

-- Rankings, latest month. Trusts need 5,000+ waiting, so that small specialist lists
-- do not fill both ends of the table.
create or replace table mart.trust_ranking as
with latest as (
    select * from mart.provider_monthly
    where month = (select max(month) from cln.months)
      and provider_type = 'NHS trust' and waiting >= 5000
)
select rank() over (order by l.pct_within_18 desc) as rank_18_weeks,
       rank() over (order by l.pct_over_52 desc)   as rank_most_over_52,
       count(*) over ()                            as trusts_ranked,
       l.*,
       l.pct_within_18 - y.pct_within_18           as pct_within_18_change_12m
from latest l
left join mart.provider_monthly y
  on y.provider_code = l.provider_code and y.month = (l.month - interval 12 month)::date
order by rank_18_weeks, provider_name;

create or replace table mart.specialty_ranking as
select rank() over (order by l.pct_within_18 desc) as rank_18_weeks,
       l.*,
       l.pct_within_18 - y.pct_within_18           as pct_within_18_change_12m
from mart.specialty_monthly l
left join mart.specialty_monthly y
  on y.specialty_code = l.specialty_code and y.month = (l.month - interval 12 month)::date
where l.month = (select max(month) from cln.months)
order by rank_18_weeks;

-- Trusts with 5,000+ waiting at some point that are absent from the latest month and have
-- no successor: they stopped submitting, and national totals fall by their patients.
create or replace table mart.trusts_not_submitting as
select provider_code, provider_name, max(month) as last_month,
       arg_max(waiting, month) as last_waiting
from mart.provider_monthly
where provider_type = 'NHS trust'
group by provider_code, provider_name
having max(month) < (select max(month) from cln.months) and max(waiting) >= 5000
order by last_waiting desc;
