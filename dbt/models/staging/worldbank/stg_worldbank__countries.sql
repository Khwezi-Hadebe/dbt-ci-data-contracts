with source as (

    select * from {{ source('worldbank', 'wdi_countries') }}

),

renamed as (

    select
        upper(iso3) as country_iso3,
        upper(iso2) as country_iso2,
        name as country_name_official,
        region,
        income_level,
        lending_type,
        nullif(capital_city, '') as capital_city,
        cast(nullif(latitude, '') as numeric(9, 5)) as latitude,
        cast(nullif(longitude, '') as numeric(9, 5)) as longitude
    from source

)

select * from renamed
