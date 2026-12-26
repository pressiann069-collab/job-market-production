-- share of jobs that mention each skill; one role with --vars 'job_title: Data Analyst'
WITH jobs AS (
    SELECT job_id FROM {{ ref('fct_job_postings') }}
    {% if var('job_title', none) %}WHERE search_term = '{{ var("job_title") }}'{% endif %}
)
SELECT
    s.display_name,
    s.category,
    COUNT(DISTINCT b.job_id) AS jobs_with_skill,
    ROUND(100.0 * COUNT(DISTINCT b.job_id) / (SELECT COUNT(*) FROM jobs), 1) AS pct_of_jobs
FROM {{ ref('bridge_job_skills') }} AS b
INNER JOIN jobs USING (job_id)
INNER JOIN {{ ref('dim_skill') }} AS s USING (skill_id)
GROUP BY s.skill_id, s.display_name, s.category
ORDER BY jobs_with_skill DESC
LIMIT 15
