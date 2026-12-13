-- The scorecard is about South Africa, so every catalogue indicator needs at least one
-- South African value. Returns the indicators that have none.

select indicators.indicator_code
from {{ ref('dim_indicator') }} as indicators
left join {{ ref('sa_vs_sadc_scorecard') }} as scorecard
    on indicators.indicator_code = scorecard.indicator_code
where scorecard.indicator_code is null
