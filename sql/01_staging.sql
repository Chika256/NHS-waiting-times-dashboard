-- Staging: one row per month, provider, commissioner basis, pathway type and specialty.
-- Types are fixed and codes trimmed here. Blank week bands mean "no patients".
create schema if not exists stg;

create or replace table stg.rtt as
with typed as (
    select
        strptime(trim("Period"), 'RTT-%B-%Y')::date as month,
        upper(trim("Provider Org Code"))            as provider_code,
        upper(trim("Provider Org Name"))            as provider_name,
        -- NONC = commissioned outside England. Published England totals leave it out.
        upper(trim("Commissioner Org Code")) <> 'NONC' as is_england,
        trim("RTT Part Type")                       as part_type,
        trim("Treatment Function Code")             as specialty_code,
        trim("Treatment Function Name")             as specialty_name,
        coalesce(try_cast("Total All" as bigint), 0) as pathways,
        coalesce(try_cast(columns('^Gt \d+') as bigint), 0)
    from raw.rtt_extract
)
select
    month, provider_code, is_england, part_type, specialty_code,
    max(provider_name)  as provider_name,
    max(specialty_name) as specialty_name,
    sum(pathways)       as pathways,
    sum(columns('^Gt \d+'))
from typed
group by month, provider_code, is_england, part_type, specialty_code;
