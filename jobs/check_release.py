"""Last task of the nightly job: compare the new tables with the raw data and record the run.

Usage: check_release.py <target catalog> <raw catalog> <job run id>
Fails when a total does not match. Every run adds one row to <target catalog>.ops.release_log.
"""
import sys

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
target, raw, run_id = sys.argv[1:4]
CLEAN = f"{raw}.jobs.raw_job_postings WHERE error IS NOT TRUE AND job_id IS NOT NULL"

checks = {
    "jobs": (f"SELECT COUNT(DISTINCT job_id) FROM {CLEAN}", f"SELECT COUNT(*) FROM {target}.marts.fct_job_postings"),
    "latest day": (f"SELECT MAX(CAST(search_date AS DATE)) FROM {CLEAN}", f"SELECT MAX(CAST(search_date AS DATE)) FROM {target}.marts.fct_job_postings"),
    "jobs counted by company": (f"SELECT COUNT(*) FROM {target}.marts.fct_job_postings WHERE company_name IS NOT NULL", f"SELECT SUM(total_job_postings) FROM {target}.marts.dim_company"),
    "job-skill links": (f"SELECT COUNT(*) FROM {raw}.jobs.raw_job_skills", f"SELECT COUNT(*) FROM {target}.marts.bridge_job_skills"),
    "current versions in history": (f"SELECT COUNT(DISTINCT job_id) FROM {CLEAN}", f"SELECT COUNT_IF(dbt_valid_to IS NULL) FROM {target}.snapshots.job_postings_snapshot"),
}

failed = []
for name, queries in checks.items():
    expected, actual = (str(spark.sql(q).first()[0]) for q in queries)
    print(f"{'MATCH   ' if expected == actual else 'MISMATCH'} {name}: expected {expected}, found {actual}")
    if expected != actual:
        failed.append(name)

spark.sql(f"CREATE SCHEMA IF NOT EXISTS {target}.ops")
spark.sql(f"CREATE TABLE IF NOT EXISTS {target}.ops.release_log (run_id STRING, checked_at TIMESTAMP, jobs BIGINT, versions BIGINT, passed BOOLEAN)")
spark.sql(f"""
    INSERT INTO {target}.ops.release_log
    SELECT '{int(run_id)}', current_timestamp(),
           (SELECT COUNT(*) FROM {target}.marts.fct_job_postings),
           (SELECT COUNT(*) FROM {target}.snapshots.job_postings_snapshot),
           {not failed}
""")
if failed:
    raise SystemExit(f"Checks failed: {', '.join(failed)}")
