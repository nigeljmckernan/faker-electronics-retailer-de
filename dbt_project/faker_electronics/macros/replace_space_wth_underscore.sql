{% macro replace_space_with_underscore(column_name) %}
    replace({{ column_name }}, ' ', '_')
{% endmacro %}