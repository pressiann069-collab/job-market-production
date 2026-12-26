-- a range must not start above its end; catches a wrongly parsed K, M, B or T
SELECT job_id, job_salary, salary_min, salary_max
FROM {{ ref('stg_job_postings') }}
WHERE salary_min > salary_max
