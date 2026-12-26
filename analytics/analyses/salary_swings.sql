-- the largest changes in a posting's USD yearly maximum salary
SELECT
    job_id,
    MAX_BY(job_title, dbt_valid_from) AS job_title,
    MAX_BY(company_name, dbt_valid_from) AS company_name,
    MIN(salary_max) AS lowest_posted,
    MAX(salary_max) AS highest_posted,
    MAX(salary_max) - MIN(salary_max) AS salary_swing
FROM {{ ref('job_postings_snapshot') }}
WHERE salary_currency = 'USD' AND salary_period = 'year'
GROUP BY job_id
HAVING COUNT(DISTINCT salary_max) > 1
ORDER BY salary_swing DESC
LIMIT 10
