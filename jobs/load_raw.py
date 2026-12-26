"""Task 1 of the nightly job: bring the course files into the raw catalog.

Runs on Databricks. Files already in the Volume are not downloaded again.
The first argument chooses another catalog, for tests.
Tables are replaced only when every new load has at least as many rows as the current table.
"""
import os
import shutil
import sys
import tempfile
import urllib.request

from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()

COURSE = "https://github.com/lukebarousse/dbt_Analytics_Engineering_Course"
RELEASE = f"{COURSE}/releases/download/dataset-v1"
SKILLS = "https://raw.githubusercontent.com/lukebarousse/dbt_Analytics_Engineering_Course/main/project_2/analytics/seeds/skill_categories.csv"
RAW = sys.argv[1] if len(sys.argv) > 1 else "raw"
VOLUME = f"/Volumes/{RAW}/jobs/files"

MONTHS = [f"2025-{m:02d}" for m in range(7, 13)] + [f"2026-{m:02d}" for m in range(1, 7)]
FILES = {f"raw_job_postings_{m}.parquet": f"{RELEASE}/raw_job_postings_{m}.parquet" for m in MONTHS}
FILES["raw_job_skills.parquet"] = f"{RELEASE}/raw_job_skills.parquet"
FILES["skill_categories.csv"] = SKILLS

for statement in (
    f"CREATE CATALOG IF NOT EXISTS {RAW}",
    "CREATE CATALOG IF NOT EXISTS prod",
    f"CREATE SCHEMA IF NOT EXISTS {RAW}.jobs",
    f"CREATE VOLUME IF NOT EXISTS {RAW}.jobs.files",
):
    spark.sql(statement)

present = set(os.listdir(VOLUME))
for name, url in FILES.items():
    if name in present:
        print(f"already have {name}")
        continue
    # download completely first, so an interrupted download never reaches the Volume
    with tempfile.TemporaryDirectory() as folder:
        local = os.path.join(folder, name)
        urllib.request.urlretrieve(url, local)
        shutil.copyfile(local, f"{VOLUME}/{name}")
    print(f"downloaded {name}")

PARQUET = "format => 'parquet', schemaEvolutionMode => 'rescue'"
CSV = "format => 'csv', header => true, schema => 'skill_id STRING, display_name STRING, category STRING, subcategory STRING'"
TABLES = {
    "raw_job_postings": f"SELECT * EXCEPT (_rescued_data) FROM read_files('{VOLUME}/raw_job_postings_*.parquet', {PARQUET})",
    "raw_job_skills": f"SELECT * EXCEPT (_rescued_data) FROM read_files('{VOLUME}/raw_job_skills.parquet', {PARQUET})",
    "raw_skill_categories": f"SELECT * FROM read_files('{VOLUME}/skill_categories.csv', {CSV})",
}
# check every table first, then replace: a bad file leaves all of them as they were
counts = {}
for table, query in TABLES.items():
    name = f"{RAW}.jobs.{table}"
    new = spark.sql(f"SELECT COUNT(*) FROM ({query})").first()[0]
    old = spark.table(name).count() if spark.catalog.tableExists(name) else 0
    if new == 0 or new < old:
        raise ValueError(f"{name}: the new load has {new:,} rows, the current table {old:,}. No table was replaced.")
    counts[name] = new

for table, query in TABLES.items():
    spark.sql(f"CREATE OR REPLACE TABLE {RAW}.jobs.{table} AS {query}")
for name, rows in counts.items():
    print(f"{name}: {rows:,} rows")
