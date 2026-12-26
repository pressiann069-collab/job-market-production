{#- 'Paid time off' becomes paid_time_off, so a label can name a column. -#}
{% macro slugify(text) -%}
{{ text | lower | replace(' ', '_') }}
{%- endmacro %}
