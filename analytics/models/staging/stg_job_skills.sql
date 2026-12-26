-- one row per job and skill keyword; one skill can match two keywords (spark, pyspark)
SELECT
    job_id,
    skill_id,
    TRIM(skill_keyword) AS skill_keyword
FROM {{ source('jobs', 'raw_job_skills') }}
