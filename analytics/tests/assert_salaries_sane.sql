-- USD yearly salaries of 1,000,000 or more; warns because these are typing errors in the source
{{ config(severity='warn') }}

SELECT job_id, company_name, job_title, job_salary, searched_at
FROM {{ ref('stg_job_postings') }}
WHERE salary_period = 'year'
  AND salary_currency = 'USD'
  AND salary_max >= 1000000
