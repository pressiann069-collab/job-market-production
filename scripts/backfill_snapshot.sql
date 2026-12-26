-- Rebuilds the snapshot as if `dbt snapshot` had run every night, up to and including :through.
-- Run once in the Databricks SQL editor; `dbt snapshot` continues from there.
CREATE OR REPLACE TABLE prod.snapshots.job_postings_snapshot AS
WITH daily AS (
    -- the latest scrape of each job on each day
    SELECT *
    FROM prod.staging.stg_job_postings
    WHERE search_date <= CAST(:through AS DATE)
    QUALIFY ROW_NUMBER() OVER (PARTITION BY job_id, search_date ORDER BY searched_at DESC, job_title, company_name) = 1
),
fingerprinted AS (
    -- the same 13 columns the snapshot checks; TO_JSON keeps NULL different from an empty text
    SELECT *, MD5(TO_JSON(STRUCT(
        job_title, company_name, job_location, job_schedule_type, job_work_from_home,
        salary_min, salary_max, salary_period, salary_currency,
        has_health_insurance, has_dental_insurance, has_paid_time_off, has_no_degree_mentioned
    ))) AS fingerprint
    FROM daily
),
versions AS (
    -- keep a row only when its content differs from the previous scrape
    SELECT *
    FROM fingerprinted
    QUALIFY fingerprint IS DISTINCT FROM LAG(fingerprint) OVER (PARTITION BY job_id ORDER BY searched_at)
)
SELECT
    * EXCEPT (fingerprint),
    MD5(CONCAT(job_id, '|', CAST(searched_at AS STRING))) AS dbt_scd_id,
    searched_at AS dbt_updated_at,
    searched_at AS dbt_valid_from,
    LEAD(searched_at) OVER (PARTITION BY job_id ORDER BY searched_at) AS dbt_valid_to
FROM versions
