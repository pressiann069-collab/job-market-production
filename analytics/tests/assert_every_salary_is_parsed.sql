-- every salary text must give a number, a period and a currency,
-- and use only the size letters that parse_salary knows (K, M, B, T)
SELECT job_id, job_salary, salary_min, salary_max, salary_period, salary_currency
FROM {{ ref('stg_job_postings') }}
WHERE job_salary IS NOT NULL
  AND (
    salary_min IS NULL OR salary_max IS NULL OR salary_period IS NULL OR salary_currency IS NULL
    OR job_salary RLIKE '[0-9](?![KkMmBbTt])[A-Za-z]'
  )
