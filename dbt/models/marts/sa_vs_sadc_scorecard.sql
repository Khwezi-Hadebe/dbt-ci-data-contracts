-- One row per indicator: South Africa's latest reported value compared with the other
-- SADC countries in the same year, and how South Africa moved over the previous decade.

with ranked as (

    select * from {{ ref('int_sadc_ranked_by_year') }}

),

indicators as (

    select * from {{ ref('dim_indicator') }}

),

south_africa as (

    select * from ranked
    where country_iso3 = 'ZAF'

),

latest_year as (

    select
        indicator_code,
        max(observation_year) as latest_year
    from south_africa
    group by indicator_code

),

latest as (

    select south_africa.*
    from south_africa
    inner join latest_year
        on
            south_africa.indicator_code = latest_year.indicator_code
            and south_africa.observation_year = latest_year.latest_year

),

decade_earlier as (

    select
        indicator_code,
        observation_year,
        observed_value
    from south_africa

)

select
    latest.indicator_code,
    indicators.short_name,
    indicators.theme,
    indicators.unit,
    indicators.better_direction,
    latest.observation_year as latest_year,
    latest.observed_value as sa_value,
    latest.sadc_median,
    latest.sadc_min,
    latest.sadc_max,
    latest.countries_reporting,
    latest.sadc_rank as sa_rank,
    latest.observed_value - latest.sadc_median as sa_gap_to_median,
    case
        when latest.better_direction = 'none' then 'not ranked'
        when latest.observed_value = latest.sadc_median then 'at median'
        when (latest.better_direction = 'higher') = (latest.observed_value > latest.sadc_median)
            then 'better than median'
        else 'worse than median'
    end as sa_position,
    decade_earlier.observed_value as sa_value_10_years_earlier,
    latest.observed_value - decade_earlier.observed_value as sa_change_over_10_years
from latest
inner join indicators
    on latest.indicator_code = indicators.indicator_code
left join decade_earlier
    on
        latest.indicator_code = decade_earlier.indicator_code
        and decade_earlier.observation_year = latest.observation_year - 10
