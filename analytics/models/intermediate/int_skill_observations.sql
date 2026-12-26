-- 3.3 million job-keyword rows reduced to one row per skill
SELECT
    skill_id,
    COUNT(DISTINCT job_id) AS postings_with_skill
FROM {{ ref('stg_job_skills') }}
GROUP BY skill_id
