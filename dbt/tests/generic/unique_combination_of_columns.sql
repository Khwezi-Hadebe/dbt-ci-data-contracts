{#
    Fails for every combination of the given columns that appears more than once.
    A small stand-in for dbt_utils.unique_combination_of_columns, so the project
    needs no packages.
#}
{% test unique_combination_of_columns(model, combination_of_columns) %}

    {%- set columns = combination_of_columns | join(', ') %}

    select
        {{ columns }},
        count(*) as occurrences
    from {{ model }}
    group by {{ columns }}
    having count(*) > 1

{% endtest %}
