"""Node: push the merged result to the branch HACS installs from.

What it does:
    Fast-forwards our branch to the prepared commit. If someone pushed to
    the branch while this run was working, the push is refused and nothing
    is released; tomorrow's run simply starts again from the new branch.

Inputs (state):  has_commits, failure, result_sha
Inputs (config): branch
Outputs (state): pushed (bool), stop_reason if the branch moved
"""
from common import log, run as run_cmd

NAME = "publish_branch"


def run(state, config):
    if state.get("failure") or "result_sha" not in state:
        return state
    if not state.get("has_commits"):
        state["pushed"] = True
        return state
    code, out = run_cmd(["git", "push", "origin", f"{state['result_sha']}:refs/heads/{config['branch']}"], check=False)
    state["pushed"] = code == 0
    if code != 0:
        state["stop_reason"] = f"{config['branch']} moved during the run; will retry next run"
        log(NAME, out.strip()[-500:])
    log(NAME, "pushed" if code == 0 else state["stop_reason"])
    return state
