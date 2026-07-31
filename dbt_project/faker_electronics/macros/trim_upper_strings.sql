{% macro trim_upper_strings(column_name) %}
    trim(upper({{ column_name }}))
{% endmacro %}