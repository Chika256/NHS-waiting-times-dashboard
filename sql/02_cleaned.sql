-- Cleaned: consistent provider codes, readable names, and week bands as rows.
create schema if not exists cln;

create or replace table cln.months as
select distinct month from stg.rtt order by month;

-- Merged trusts are carried under their successor for the whole period.
create or replace table cln.provider_map as
select distinct r.provider_code, coalesce(s.current_code, r.provider_code) as current_code
from stg.rtt r
left join raw.trust_successors s on s.old_code = r.provider_code;

create or replace table cln.providers as
with latest_name as (
    -- Prefer the name attached to the surviving code itself.
    select m.current_code as provider_code,
           arg_max(r.provider_name, (m.current_code = r.provider_code, r.month)) as raw_name
    from stg.rtt r join cln.provider_map m using (provider_code)
    group by m.current_code
)
select
    provider_code,
    -- Title case, then restore the words that title case gets wrong.
    replace(replace(replace(replace(replace(replace(
        array_to_string(list_transform(string_split(lower(raw_name), ' '),
            lambda w: upper(w[1]) || w[2:]), ' '),
        'Nhs', 'NHS'), ' And ', ' and '), ' Of ', ' of '), ' The ', ' the '),
        ' On ', ' on '), ' For ', ' for ') as provider_name,
    case when regexp_matches(provider_code, '^[RT]..$') and raw_name like '%NHS%TRUST%'
         then 'NHS trust' else 'Independent or other' end as provider_type
from latest_name;

create or replace table cln.specialties as
select specialty_code,
       case when specialty_code = 'C_999' then 'All specialties'
            when specialty_code like 'X%'
                then replace(max(specialty_name), 'Other - Other Services', 'Other - All Other Services')
            else regexp_replace(max(specialty_name), ' Service$', '') end as specialty_name
from stg.rtt group by specialty_code;

-- People still waiting (Part_2), by whole weeks waited. week = 17 is "17 to 18 weeks";
-- week = 104 is the open-ended "104 weeks or more" band.
create or replace table cln.waiting_bands as
with long as (
    unpivot (select * exclude (provider_name, specialty_name) from stg.rtt where part_type = 'Part_2')
    on columns('^Gt \d+') into name band value patients
)
select l.month, m.current_code as provider_code, l.is_england, l.specialty_code,
       regexp_extract(band, '^Gt (\d+)', 1)::int as week,
       sum(patients)::bigint as patients
from long l join cln.provider_map m using (provider_code)
where patients > 0
group by all;

-- Flow of patients: treated or discharged (1A, 1B) and new referrals starting a clock (3).
create or replace table cln.activity as
select month,
       sum(pathways) filter (part_type in ('Part_1A', 'Part_1B'))::bigint as completed_pathways,
       sum(pathways) filter (part_type = 'Part_3')::bigint                as new_pathways
from stg.rtt
where is_england and specialty_code = 'C_999'
group by month;
