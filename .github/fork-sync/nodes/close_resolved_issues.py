"""Node: close old "Upstream sync" issues once a newer sync has landed.

What it does:
    After a successful push, any open sync issue is out of date (the branch
    now holds an upstream release at least as new), so each one gets a
    short comment and is closed.

Inputs (state):  pushed, upstream_tag, release_tag
Inputs (config): none
Outputs (state): unchanged.
"""
from common import log
from issues import close_issue, open_sync_issues

NAME = "close_resolved_issues"


def run(state, config):
    if not state.get("pushed"):
        return state
    done = state.get("release_tag") or state["upstream_tag"]
    for number, title in open_sync_issues():
        close_issue(number, f"Superseded: upstream {state['upstream_tag']} is now merged ({done}).")
        log(NAME, f"closed #{number} ({title})")
    return state
