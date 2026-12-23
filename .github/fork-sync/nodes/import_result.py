"""Node: load the commits the prepare job made into this checkout.

What it does:
    Reads the git bundle written by export_result and checks it holds
    exactly the commit the state file says it should.

Inputs (state):  action, failure, result_sha, has_commits
Inputs (env):    FORK_SYNC_OUT (folder downloaded from the prepare job)
Outputs (state): unchanged (raises if the bundle doesn't match).
"""
import os

from common import git, log
from export_result import BUNDLE_NAME, RESULT_BRANCH

NAME = "import_result"


def run(state, config):
    if not state.get("has_commits") or state.get("failure"):
        return state
    path = os.path.join(os.environ["FORK_SYNC_OUT"], BUNDLE_NAME)
    git("fetch", path, f"{RESULT_BRANCH}:{RESULT_BRANCH}")
    got = git("rev-parse", RESULT_BRANCH)
    if got != state["result_sha"]:
        raise RuntimeError(f"bundle holds {got}, state expects {state['result_sha']}")
    log(NAME, f"loaded {got[:7]}")
    return state
