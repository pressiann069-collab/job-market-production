-- skills that are both requested and well paid: Data Analyst jobs with USD yearly pay
-- the median and a floor of 100 salaried jobs keep single high salaries from deciding the order
WITH pay AS (
    SELECT job_id, salary_avg
    FROM {{ ref('fct_job_postings') }}
    WHERE salary_currency = 'USD' AND salary_period = 'year' AND salary_avg IS NOT NULL
      AND search_term = '{{ var("job_title", "Data Analyst") }}'
),
job_skill AS (
    SELECT DISTINCT job_id, skill_id FROM {{ ref('bridge_job_skills') }}
)
SELECT
    s.display_name,
    s.category,
    COUNT(*) AS salaried_jobs,
    ROUND(MEDIAN(pay.salary_avg)) AS median_salary_usd,
    (SELECT ROUND(MEDIAN(salary_avg)) FROM pay) AS role_median_usd
FROM job_skill
INNER JOIN pay USING (job_id)
INNER JOIN {{ ref('dim_skill') }} AS s USING (skill_id)
GROUP BY s.skill_id, s.display_name, s.category
HAVING COUNT(*) >= 100
ORDER BY median_salary_usd DESC, salaried_jobs DESC
