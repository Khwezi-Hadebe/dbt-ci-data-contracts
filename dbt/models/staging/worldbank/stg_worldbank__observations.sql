-- One row per country, indicator and year, typed. Missing values stay as null here;
-- the intermediate layer decides what to do with them.

with source as (

    select * from {{ source('worldbank', 'wdi_observations') }}

),

typed as (

    select
        upper(country_iso3) as country_iso3,
        indicator_code,
        cast(year as integer) as observation_year,
        cast(nullif(value, '') as numeric) as observed_value,
        nullif(obs_status, '') as observation_status,
        _loaded_at as loaded_at
    from source

)

select * from typed
