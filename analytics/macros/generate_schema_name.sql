{#- Override of dbt's built-in macro: use the schema name from dbt_project.yml as written
    (staging), instead of joining it to the profile schema (default_staging). -#}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
