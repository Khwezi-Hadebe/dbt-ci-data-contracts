with members as (

    select * from {{ ref('sadc_member_states') }}

),

countries as (

    select * from {{ ref('stg_worldbank__countries') }}

)

select
    cast(members.country_iso3 as text) as country_iso3,
    countries.country_iso2,
    members.country_name,
    countries.country_name_official,
    countries.region,
    countries.income_level,
    members.is_sacu_member,
    members.country_iso3 = 'ZAF' as is_south_africa,
    countries.capital_city,
    countries.latitude,
    countries.longitude
from members
inner join countries
    on members.country_iso3 = countries.country_iso3
