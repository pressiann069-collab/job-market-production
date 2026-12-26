-- links jobs to skills; the join keeps only jobs that exist in the fact table
SELECT
    job_id,
    skill_id,
    skill_keyword
FROM {{ ref('stg_job_skills') }}
INNER JOIN (SELECT job_id FROM {{ ref('fct_job_postings') }}) USING (job_id)
