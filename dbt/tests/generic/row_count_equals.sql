{#
    Fails when the model does not have exactly `expected` rows.
    Catches a join that silently drops or duplicates countries.
#}
{% test row_count_equals(model, expected) %}

    select count(*) as actual_rows
    from {{ model }}
    having count(*) != {{ expected }}

{% endtest %}
