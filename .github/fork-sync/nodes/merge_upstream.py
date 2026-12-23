"""Node: merge the upstream release into our branch.

What it does:
    Runs a normal git merge of the upstream release tag. Conflicts in files
    we rebuild anyway (e.g. a bundled wallpanel.js) are settled by taking
    upstream's copy, because rebuild_generated replaces them next. Any other
    conflict means a person has to look: the merge is undone and the run is
    marked as failed with the list of files.

Inputs (state):  action, upstream_tag, upstream_sha
Inputs (config): generated_files (paths rebuilt after the merge)
Outputs (state): failure = {kind: "conflict", files: [...]} when it can't merge
"""
from common import git, log, run as run_cmd

NAME = "merge_upstream"


def conflicted_files():
    out = git("diff", "--name-only", "--diff-filter=U")
    return [line for line in out.splitlines() if line]


def run(state, config):
    if state.get("action") != "merge":
        return state
    message = f"Merge upstream {state['upstream_tag']}"
    code, _ = run_cmd(["git", "merge", "--no-ff", "--no-edit", "-m", message, state["upstream_sha"]], check=False)
    if code == 0:
        log(NAME, f"merged {state['upstream_tag']} cleanly")
        return state

    generated = set(config.get("generated_files", []))
    remaining = []
    for path in conflicted_files():
        if path in generated:
            git("checkout", "--theirs", "--", path)
            git("add", "--", path)
        else:
            remaining.append(path)

    if remaining:
        git("merge", "--abort")
        state["failure"] = {"kind": "conflict", "files": remaining}
        log(NAME, f"conflicts in {len(remaining)} file(s): {', '.join(remaining)}")
        return state

    git("commit", "--no-edit")
    log(NAME, "merged; only rebuilt files conflicted")
    return state
