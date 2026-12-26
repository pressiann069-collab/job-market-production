"""Recalculate the key numbers from the original files, without dbt, and compare them with Databricks.

Run from the project root:  uv run python scripts/validate.py
The salary texts are parsed again here with separate Python code, not with the dbt macro.
"""
import os
import re
import time

import duckdb
from databricks.sdk import WorkspaceClient

CATALOG = os.environ.get("VALIDATE_CATALOG", "prod")
SIZE = {"": 1, "K": 1e3, "M": 1e6, "B": 1e9, "T": 1e12}


def midpoint(text):
    ends = [float(n.replace(",", "")) * SIZE[s] for n, s in re.findall(r"(\d[\d,.]*)([KMBT]?)", text)]
    return (ends[0] + ends[-1]) / 2


def is_usd_year(text):
    return text[0].isdigit() and text.endswith("a year")


w = WorkspaceClient(host="https://" + os.environ["DATABRICKS_HOST"].removeprefix("https://"), auth_type="external-browser")


def cloud(query):
    r = w.statement_execution.execute_statement(query, os.environ["DATABRICKS_WAREHOUSE_ID"], wait_timeout="50s")
    while r.status.state.value in ("PENDING", "RUNNING"):
        time.sleep(1)
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state.value != "SUCCEEDED":
        raise SystemExit(r.status.error.message)
    return tuple(round(float(v), 2) for v in r.result.data_array[0])


db = duckdb.connect()
db.execute("""
    CREATE TABLE jobs AS
    SELECT job_id, search_term, company_name, job_salary
    FROM read_parquet('data/raw/raw_job_postings_*.parquet')
    WHERE error IS NOT TRUE AND job_id IS NOT NULL
    QUALIFY row_number() OVER (PARTITION BY job_id ORDER BY search_time DESC, job_title, trim(company_name)) = 1
""")


def local(query):
    return tuple(round(float(v), 2) for v in db.execute(query).fetchone())


pay = [midpoint(t) for (t,) in db.execute("SELECT job_salary FROM jobs WHERE job_salary IS NOT NULL").fetchall() if is_usd_year(t)]

checks = {
    "jobs": (local("SELECT count(*) FROM jobs"), cloud(f"SELECT COUNT(*) FROM {CATALOG}.marts.fct_job_postings")),
    "jobs per role (DA, DE, DS)": (
        local("SELECT " + ",".join(f"count(*) FILTER (search_term = '{r}')" for r in ("Data Analyst", "Data Engineer", "Data Scientist")) + " FROM jobs"),
        cloud("SELECT " + ",".join(f"COUNT_IF(search_term = '{r}')" for r in ("Data Analyst", "Data Engineer", "Data Scientist")) + f" FROM {CATALOG}.marts.fct_job_postings")),
    "companies": (
        local("SELECT count(DISTINCT trim(company_name)) FROM jobs"),
        cloud(f"SELECT COUNT(*) FROM {CATALOG}.marts.dim_company")),
    "USD yearly salaries (count, sum)": (
        (float(len(pay)), round(sum(pay), 2)),
        cloud(f"SELECT COUNT(salary_avg), SUM(salary_avg) FROM {CATALOG}.marts.fct_job_postings WHERE salary_currency = 'USD' AND salary_period = 'year'")),
    "job-skill rows": (
        local("SELECT count(*) FROM 'data/raw/raw_job_skills.parquet' JOIN jobs USING (job_id)"),
        cloud(f"SELECT COUNT(*) FROM {CATALOG}.marts.bridge_job_skills")),
}

failed = 0
for name, (a, b) in checks.items():
    ok = a == b
    failed += not ok
    print(f"{'MATCH   ' if ok else 'MISMATCH'} {name}: files {a} | Databricks {b}")
print(f"{len(checks) - failed} of {len(checks)} checks match")
raise SystemExit(failed > 0)
