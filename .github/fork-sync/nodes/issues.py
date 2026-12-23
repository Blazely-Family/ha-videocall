"""Helpers for the GitHub issues fork-sync opens when it can't merge.

What it does:
    Finds, opens and closes this repo's "Upstream sync" issues through the
    GitHub REST API (gh api). Every issue title starts with TITLE_PREFIX and
    the upstream tag, which is how runs recognise their own issues.

Inputs:  GH_TOKEN and GITHUB_REPOSITORY in the environment.
Outputs: issue numbers (ints) or None.
"""
import json
import os

from common import run

TITLE_PREFIX = "Upstream sync:"


def _api(*args):
    _, out = run(["gh", "api", *args])
    return json.loads(out) if out.strip() else None


def _repo():
    return os.environ["GITHUB_REPOSITORY"]


def sync_issue_title(upstream_tag):
    """Title used for the issue about one upstream release."""
    return f"{TITLE_PREFIX} {upstream_tag} needs a hand merge"


def open_sync_issues():
    """All open issues this tool opened, as a list of (number, title).

    Returns an empty list if issues are switched off for the repo (forks
    start that way), so a successful sync never fails over it. Opening an
    issue on such a repo still fails loudly, which fails the run and makes
    GitHub email about it instead.
    """
    found = []
    page = 1
    while True:
        code, out = run(["gh", "api", f"repos/{_repo()}/issues?state=open&per_page=100&page={page}"], check=False)
        if code != 0:
            return found
        batch = json.loads(out)
        found += [(i["number"], i["title"]) for i in batch
                  if "pull_request" not in i and i["title"].startswith(TITLE_PREFIX)]
        if len(batch) < 100:
            return found
        page += 1


def find_open_sync_issue(upstream_tag):
    """Number of the open issue for this upstream release, or None."""
    title = sync_issue_title(upstream_tag)
    for number, existing in open_sync_issues():
        if existing == title:
            return number
    return None


def open_issue(title, body, assignees):
    """Open a new issue and return its number."""
    args = [f"repos/{_repo()}/issues", "-X", "POST", "-f", f"title={title}", "-f", f"body={body}"]
    for name in assignees:
        args += ["-f", f"assignees[]={name}"]
    return _api(*args)["number"]


def close_issue(number, comment):
    """Comment on an issue and close it."""
    _api(f"repos/{_repo()}/issues/{number}/comments", "-X", "POST", "-f", f"body={comment}")
    _api(f"repos/{_repo()}/issues/{number}", "-X", "PATCH", "-f", "state=closed")
