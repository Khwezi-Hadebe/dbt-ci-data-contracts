-- Shares (unemployment, electricity access, internet use and so on) must lie between
-- 0 and 100. A value outside that range means a unit changed upstream.

select
    facts.country_iso3,
    facts.indicator_code,
    facts.observation_year,
    facts.observed_value
from {{ ref('fct_indicator_annual') }} as facts
inner join {{ ref('dim_indicator') }} as indicators
    on facts.indicator_code = indicators.indicator_code
where
    indicators.unit = 'percent_share'
    and (facts.observed_value < 0 or facts.observed_value > 100)
