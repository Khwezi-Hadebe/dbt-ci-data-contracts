-- One row per SADC country, indicator and year with a reported value, plus the change
-- from that country's previous reported year for the same indicator.

with observations as (

    select * from {{ ref('int_sadc_observations') }}

),

with_previous as (

    select
        country_iso3,
        indicator_code,
        observation_year,
        observed_value,
        lag(observation_year) over country_indicator as previous_year,
        lag(observed_value) over country_indicator as previous_value
    from observations
    window country_indicator as (
        partition by country_iso3, indicator_code
        order by observation_year
    )

)

select
    cast(country_iso3 as text) as country_iso3,
    indicator_code,
    observation_year,
    observed_value,
    previous_year,
    previous_value,
    observed_value - previous_value as change_from_previous
from with_previous
