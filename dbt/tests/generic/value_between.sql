{#
    Fails for rows where the column is outside [min_value, max_value].
    Use the standard `config: where:` to limit the check to part of the table.
#}
{% test value_between(model, column_name, min_value, max_value) %}

    select *
    from {{ model }}
    where {{ column_name }} < {{ min_value }} or {{ column_name }} > {{ max_value }}

{% endtest %}
