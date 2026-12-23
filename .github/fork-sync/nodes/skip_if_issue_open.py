"""Node: stop early if this upstream release already has an open sync issue.

What it does:
    When an earlier run could not merge this upstream release, it opened a
    GitHub issue. Until that issue is closed (or someone merges the release
    by hand) there is no point retrying every day, so this run stops here.

Inputs (state):  action, upstream_tag
Inputs (config): none
Outputs (state): action set to "none" and stop_reason when an issue is open
"""
from common import log
from issues import find_open_sync_issue

NAME = "skip_if_issue_open"


def run(state, config):
    if state.get("action") != "merge":
        return state
    issue = find_open_sync_issue(state["upstream_tag"])
    if issue:
        state["action"] = "none"
        state["stop_reason"] = f"issue #{issue} is already open for {state['upstream_tag']}"
        log(NAME, state["stop_reason"])
    return state
