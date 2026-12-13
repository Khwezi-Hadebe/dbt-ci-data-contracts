-- Observations for SADC member states and catalogue indicators only, with missing
-- values removed. Everything downstream can assume a real number in observed_value.

with observations as (

    select * from {{ ref('stg_worldbank__observations') }}

),

members as (

    select * from {{ ref('sadc_member_states') }}

),

catalogue as (

    select * from {{ ref('indicator_catalogue') }}

)

select
    observations.country_iso3,
    observations.indicator_code,
    observations.observation_year,
    observations.observed_value,
    catalogue.better_direction
from observations
inner join members
    on observations.country_iso3 = members.country_iso3
inner join catalogue
    on observations.indicator_code = catalogue.indicator_code
where observations.observed_value is not null
