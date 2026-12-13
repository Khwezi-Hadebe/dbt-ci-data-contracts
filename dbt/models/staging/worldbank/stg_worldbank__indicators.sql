with source as (

    select * from {{ source('worldbank', 'wdi_indicators') }}

),

renamed as (

    select
        indicator_code,
        name as indicator_name,
        nullif(source_note, '') as definition,
        nullif(source_organization, '') as source_organization
    from source

)

select * from renamed
