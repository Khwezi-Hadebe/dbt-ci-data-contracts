-- For every indicator and year: each country's rank among the SADC countries that
-- reported a value, plus the SADC median, minimum, maximum and number reporting.
-- Rank 1 is the best value: the highest when better_direction is 'higher', the
-- lowest when it is 'lower'. Indicators with no direction are not ranked.

with observations as (

    select * from {{ ref('int_sadc_observations') }}

),

ranked as (

    select
        country_iso3,
        indicator_code,
        observation_year,
        observed_value,
        better_direction,
        case
            when better_direction = 'none' then null
            else rank() over (
                partition by indicator_code, observation_year
                order by
                    case
                        when better_direction = 'lower' then observed_value
                        else -observed_value
                    end
            )
        end as sadc_rank
    from observations

),

year_summary as (

    select
        indicator_code,
        observation_year,
        count(*) as countries_reporting,
        percentile_cont(0.5) within group (order by observed_value) as sadc_median,
        min(observed_value) as sadc_min,
        max(observed_value) as sadc_max
    from observations
    group by indicator_code, observation_year

)

select
    ranked.country_iso3,
    ranked.indicator_code,
    ranked.observation_year,
    ranked.observed_value,
    ranked.better_direction,
    ranked.sadc_rank,
    year_summary.countries_reporting,
    cast(year_summary.sadc_median as numeric) as sadc_median,
    year_summary.sadc_min,
    year_summary.sadc_max
from ranked
inner join year_summary
    on
        ranked.indicator_code = year_summary.indicator_code
        and ranked.observation_year = year_summary.observation_year
