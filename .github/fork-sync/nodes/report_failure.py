"""Node: open a GitHub issue when the merge, build or checks failed.

What it does:
    Writes up what went wrong (conflicting files, or the failing command and
    the end of its output) with a link to the run, and assigns the people in
    the config's notify list so GitHub notifies them. Nothing was pushed or
    released in this case.

Inputs (state):  failure, upstream_tag
Inputs (config): upstream_repo, branch, notify (list of GitHub logins)
Outputs (state): issue (number)
"""
import os

from common import log
from issues import find_open_sync_issue, open_issue, sync_issue_title

NAME = "report_failure"


def describe(failure):
    if failure["kind"] == "conflict":
        files = "\n".join(f"- `{path}`" for path in failure["files"])
        return f"The merge conflicts in these files:\n\n{files}"
    if failure["kind"] == "build":
        return f"The merge was clean but the build failed:\n\n```\n{failure['log']}\n```"
    return (f"The merge was clean but `{failure['command']}` failed:\n\n"
            f"```\n{failure['log']}\n```")


def run(state, config):
    failure = state.get("failure")
    if not failure or find_open_sync_issue(state["upstream_tag"]):
        return state
    run_url = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
    upstream = f"https://github.com/{config['upstream_repo']}/releases/tag/{state['upstream_tag']}"
    body = "\n".join([
        f"Upstream released [{state['upstream_tag']}]({upstream}) but it couldn't be merged into "
        f"`{config['branch']}` automatically, so nothing was released.",
        "",
        describe(failure),
        "",
        f"Run: {run_url}",
        "",
        "To fix: merge the upstream tag by hand on a branch, resolve, and merge to "
        f"`{config['branch']}`. The next run sees it's merged, publishes the release and closes this issue.",
    ])
    state["issue"] = open_issue(sync_issue_title(state["upstream_tag"]), body, config.get("notify", []))
    log(NAME, f"opened issue #{state['issue']}")
    return state
