"""Node: rebuild bundled files after the merge.

What it does:
    Runs the repo's build command (e.g. "npm ci && npm run build") so files
    like a minified card bundle match the merged source and the new version,
    then folds them into this run's last commit (or a new commit if this run
    hasn't made one). Runs with GitHub tokens removed from the
    environment, because it executes upstream code.

Inputs (state):  action, failure
Inputs (config): build_command (string, optional), generated_files, branch
Outputs (state): failure = {kind: "build", log: "..."} if the build fails
"""
from common import git, log, run as run_cmd

NAME = "rebuild_generated"


def run(state, config):
    if state.get("action") not in ("merge", "release_only") or state.get("failure") or not config.get("build_command"):
        return state
    code, out = run_cmd(config["build_command"], shell=True, check=False, strip_tokens=True)
    if code != 0:
        state["failure"] = {"kind": "build", "log": out[-4000:]}
        log(NAME, "build failed")
        return state
    git("add", "--", *config.get("generated_files", []))
    if git("diff", "--cached", "--name-only"):
        if git("rev-parse", "HEAD") != git("rev-parse", f"origin/{config['branch']}"):
            git("commit", "--amend", "--no-edit")
        else:
            git("commit", "-m", "Rebuild bundled files")
        log(NAME, "rebuilt files committed")
    else:
        log(NAME, "rebuild produced no changes")
    return state

