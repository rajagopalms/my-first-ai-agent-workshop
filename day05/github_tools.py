"""Day 5: two read-only GitHub tools the model will be allowed to call.

The model never talks to GitHub itself. It asks for one of these functions,
our code runs it, and only the (masked, trimmed) result goes back to the model.
Both functions use HTTP GET only, so they cannot change anything in the repo.

Needs in .env:
    GITHUB_REPO=<owner>/<repo>
    GITHUB_TOKEN=<output of `gh auth token`>

Usage (no model involved, just checks the tools work):
    python day05/github_tools.py
"""

import os
import re
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent

# Reuse the day 2 code instead of copying it: put day02/ on the import path.
sys.path.insert(0, str(ROOT / "day02"))
from explain_log import trim
from mask_secrets import mask

load_dotenv()

API = "https://api.github.com"

# The REST log puts a timestamp in front of every line: "2026-11-27T09:12:03.1234567Z text".
TIMESTAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T[\d:.]+Z ?", re.MULTILINE)


def _repo() -> str:
    repo = os.getenv("GITHUB_REPO")
    if not repo:
        sys.exit("Set GITHUB_REPO=<owner>/<repo> in .env")
    return repo


def _get(path: str, **params) -> httpx.Response:
    """The only way these tools reach GitHub: a GET request. No POST, PUT or DELETE."""
    token = os.getenv("GITHUB_TOKEN")
    if not token:
        sys.exit("Set GITHUB_TOKEN in .env (output of `gh auth token`)")
    response = httpx.get(
        f"{API}{path}",
        params=params,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
        follow_redirects=True,  # the logs endpoint answers 302 -> the real log file
        timeout=30,
    )
    response.raise_for_status()
    return response


def list_failed_runs(limit: int = 5, branch: str | None = None) -> list[dict]:
    """Return the most recent failed workflow runs, newest first, with only the useful fields.

    With `branch`, only runs on that branch. It is added only when set: httpx would send
    None as `?branch=`, which GitHub reads as "the empty branch" and returns nothing.

    GitHub drops runs when `branch` and `status` are combined (seen Nov 29, 2026:
    run 45847889567 was missing from `?branch=fail/failing-test&status=failure`).
    So with a branch we fetch that branch's runs without `status` and keep the
    failures here. The conclusion check also runs without a branch, as a safety net.
    """
    if branch:
        params = {"branch": branch, "per_page": 50}  # some of these may have passed
    else:
        params = {"status": "failure", "per_page": limit}
    data = _get(f"/repos/{_repo()}/actions/runs", **params).json()
    failed = [run for run in data["workflow_runs"] if run["conclusion"] == "failure"]
    return [
        {
            "id": run["id"],
            "name": run["name"],
            "head_branch": run["head_branch"],
            "created_at": run["created_at"],
            "html_url": run["html_url"],
        }
        for run in failed[:limit]
    ]


def get_failed_job_log(run_id: int, max_lines: int = 80) -> str:
    """Return the masked, trimmed log of the first failed job in a run."""
    jobs = _get(f"/repos/{_repo()}/actions/runs/{run_id}/jobs").json()["jobs"]
    failed = [job for job in jobs if job["conclusion"] == "failure"]
    if not failed:
        return f"Run {run_id} has no failed job."
    job = failed[0]

    log = _get(f"/repos/{_repo()}/actions/jobs/{job['id']}/logs").text
    log = TIMESTAMP.sub("", log)

    # Unlike `gh --log-failed`, this log has every step, including clean-up steps
    # after the failure. Cut it just after the last error so trim() keeps the right part.
    lines = log.splitlines()
    errors = [i for i, line in enumerate(lines) if "##[error]" in line]
    if errors:
        lines = lines[: errors[-1] + 1]

    masked, _counts = mask("\n".join(lines))
    return f"Job: {job['name']}\n" + trim(masked, max_lines)


if __name__ == "__main__":
    runs = list_failed_runs()
    print(f"{len(runs)} failed runs:")
    for run in runs:
        print(f"  {run['id']}  {run['head_branch']:<30} {run['created_at']}  {run['name']}")

    if runs:
        newest = runs[0]
        print(f"\n--- log of run {newest['id']} ({newest['head_branch']}) ---")
        print(get_failed_job_log(newest["id"]))
