SELECT
    company_name,
    COUNT(*) AS total_job_postings,
    -- only USD yearly pay is averaged; the other jobs still count in the total
    AVG(CASE WHEN salary_currency = 'USD' AND salary_period = 'year' THEN salary_avg END) AS avg_salary_year
FROM {{ ref('fct_job_postings') }}
WHERE company_name IS NOT NULL
GROUP BY company_name
