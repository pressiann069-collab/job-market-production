{#- One end of a salary text as a number: '100K–186K a year' gives 100000 (min) or 186000 (max).
    A single value is both ends. Text that does not match becomes NULL instead of an error. -#}
{% macro parse_salary(part) -%}
    {%- if part == 'min' -%}
        {%- set segment = "split(job_salary, '–')[0]" -%}
    {%- else -%}
        {%- set segment = "element_at(split(job_salary, '–'), -1)" -%}
    {%- endif -%}
    TRY_CAST(REPLACE(REGEXP_EXTRACT({{ segment }}, '([0-9][0-9,.]*)', 1), ',', '') AS DECIMAL(15, 2))
        * CASE UPPER(REGEXP_EXTRACT({{ segment }}, '[0-9][0-9,.]*([KkMmBbTt])', 1))
            WHEN 'K' THEN 1000
            WHEN 'M' THEN 1000000
            WHEN 'B' THEN 1000000000
            WHEN 'T' THEN 1000000000000
            ELSE 1
          END
{%- endmacro %}
