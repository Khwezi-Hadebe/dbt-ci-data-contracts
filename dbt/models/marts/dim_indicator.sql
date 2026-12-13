with catalogue as (

    select * from {{ ref('indicator_catalogue') }}

),

indicators as (

    select * from {{ ref('stg_worldbank__indicators') }}

)

select
    catalogue.indicator_code,
    catalogue.short_name,
    indicators.indicator_name,
    catalogue.theme,
    catalogue.unit,
    catalogue.better_direction,
    indicators.definition,
    indicators.source_organization
from catalogue
inner join indicators
    on catalogue.indicator_code = indicators.indicator_code
