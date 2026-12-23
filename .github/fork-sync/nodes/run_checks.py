"""Node: run the repo's own checks on the merged result.

What it does:
    Runs each check command from the config (tests, validators). If any
    fails, nothing gets released and the run is marked failed with the end
    of the output. Runs with GitHub tokens removed from the environment,
    because it executes upstream code.

Inputs (state):  action, failure
Inputs (config): checks (list of shell commands, optional)
Outputs (state): failure = {kind: "checks", command, log} if one fails
"""
from common import log, run as run_cmd

NAME = "run_checks"


def run(state, config):
    if state.get("action") != "merge" or state.get("failure"):
        return state
    for command in config.get("checks", []):
        code, out = run_cmd(command, shell=True, check=False, strip_tokens=True)
        if code != 0:
            state["failure"] = {"kind": "checks", "command": command, "log": out[-4000:]}
            log(NAME, f"check failed: {command}")
            return state
        log(NAME, f"passed: {command}")
    return state
