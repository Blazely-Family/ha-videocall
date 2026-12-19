"""Node: hand the prepared commits from the build job to the publish job.

What it does:
    The prepare job runs upstream code, so it gets a read-only token and
    can't push. This node packs the commits it made into a git bundle file
    next to the state file; the publish job (which has write access but runs
    no upstream code) pushes them.

Inputs (state):  action, failure
Inputs (config): branch
Inputs (env):    FORK_SYNC_OUT (folder uploaded as the job artifact)
Outputs (state): result_sha, has_commits (and FORK_SYNC_OUT/sync.bundle)
"""
import os

from common import git, log

NAME = "export_result"
BUNDLE_NAME = "sync.bundle"
RESULT_BRANCH = "fork-sync-result"


def run(state, config):
    if state.get("action") not in ("merge", "release_only") or state.get("failure"):
        return state
    head = git("rev-parse", "HEAD")
    state["result_sha"] = head
    state["has_commits"] = head != git("rev-parse", f"origin/{config['branch']}")
    if state["has_commits"]:
        git("branch", "-f", RESULT_BRANCH, head)
        path = os.path.join(os.environ["FORK_SYNC_OUT"], BUNDLE_NAME)
        git("bundle", "create", path, RESULT_BRANCH, f"^origin/{config['branch']}")
        log(NAME, f"bundled commits up to {head[:7]}")
    return state
