"""Create or update the nightly Databricks job from code.

  uv run python jobs/deploy.py --source workspace   copy the local project to the workspace and run from there
  uv run python jobs/deploy.py --source git         run the main branch of the GitHub repository

Needs DATABRICKS_HOST and DATABRICKS_WAREHOUSE_ID. Signs in through the browser; stores no token.
"""
import argparse
import os
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service import compute, jobs, workspace

NAME = "job-market-nightly"
REPO = "https://github.com/pressiann069-collab/job-market-production"
ROOT = Path(__file__).resolve().parents[1]
SKIP = {"target", "dbt_packages", "dbt_internal_packages", "logs", "__pycache__"}


def client():
    host = "https://" + os.environ["DATABRICKS_HOST"].removeprefix("https://")
    return WorkspaceClient(host=host, auth_type="external-browser")


def upload(w, folder):
    """Copy the dbt project and the job scripts to the workspace."""
    files = [p for top in ("analytics", "jobs") for p in (ROOT / top).rglob("*")
             if p.is_file() and not SKIP & set(p.relative_to(ROOT).parts) and p.name not in ("profiles.yml", ".user.yml")]
    for path in files:
        target = f"{folder}/{path.relative_to(ROOT).as_posix()}"
        w.workspace.mkdirs(target.rsplit("/", 1)[0])
        w.workspace.upload(target, path.read_bytes(), format=workspace.ImportFormat.RAW, overwrite=True)
    print(f"uploaded {len(files)} files")


def tasks(source, folder, catalog="prod", raw="raw", load=True):
    prefix = "" if source == jobs.Source.GIT else f"{folder}/"

    def script(key, name, args, after=()):
        return jobs.Task(
            task_key=key, environment_key="python", timeout_seconds=1800, max_retries=1 if key == "load_raw" else 0,
            depends_on=[jobs.TaskDependency(a) for a in after],
            spark_python_task=jobs.SparkPythonTask(python_file=f"{prefix}jobs/{name}", parameters=args, source=source))

    build = f"dbt build --vars '{{raw_catalog: {raw}}}'"
    dbt = jobs.Task(
        task_key="dbt_build", environment_key="dbt", timeout_seconds=1800,
        depends_on=[jobs.TaskDependency("load_raw")] if load else [],
        dbt_task=jobs.DbtTask(
            commands=["dbt deps", "dbt debug", build], project_directory=f"{prefix}analytics",
            warehouse_id=os.environ["DATABRICKS_WAREHOUSE_ID"], catalog=catalog, schema="default", source=source))
    check = script("check_release", "check_release.py", [catalog, raw, "{{job.run_id}}"], after=["dbt_build"])
    return ([script("load_raw", "load_raw.py", [])] if load else []) + [dbt, check]


ENVIRONMENTS = [
    jobs.JobEnvironment("python", compute.Environment(environment_version="4")),
    jobs.JobEnvironment("dbt", compute.Environment(environment_version="4", dependencies=["dbt-databricks>=1.10,<2"])),
]


def main():
    source = argparse.ArgumentParser()
    source.add_argument("--source", choices=["workspace", "git"], required=True)
    git = source.parse_args().source == "git"
    w = client()
    folder = f"/Workspace/Users/{w.current_user.me().user_name}/job_market_production"
    if not git:
        upload(w, folder)
    settings = dict(
        name=NAME,
        tasks=tasks(jobs.Source.GIT if git else jobs.Source.WORKSPACE, folder),
        environments=ENVIRONMENTS,
        max_concurrent_runs=1,
        schedule=jobs.CronSchedule(quartz_cron_expression="0 17 2 * * ?", timezone_id="UTC", pause_status=jobs.PauseStatus.UNPAUSED),
    )
    if git:
        settings["git_source"] = jobs.GitSource(git_url=REPO, git_provider=jobs.GitProvider.GIT_HUB, git_branch="main")
    existing = next((j for j in w.jobs.list(name=NAME)), None)
    if existing:
        w.jobs.reset(existing.job_id, jobs.JobSettings(**settings))
        print(f"updated job {NAME}")
    else:
        w.jobs.create(**settings)
        print(f"created job {NAME}")


if __name__ == "__main__":
    main()
