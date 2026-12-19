"""Node: tag the result and publish a GitHub release so HA offers the update.

What it does:
    Depending on release.mode in the config:
      - "github_release"     creates the tag and a GitHub release directly
      - "dispatch_workflow"  pushes the tag, then starts the repo's own
                             release workflow (which builds its zip/notes)
      - "branch_only"        does nothing (HACS follows the branch's commits)

Inputs (state):  pushed, release_tag, new_version, result_sha, upstream_tag, action
Inputs (config): upstream_repo, release {mode, workflow}
Outputs (state): released (bool)
"""
import os

from common import git, log, run as run_cmd

NAME = "publish_release"


def release_notes(state, config):
    upstream = f"https://github.com/{config['upstream_repo']}/releases/tag/{state['upstream_tag']}"
    lines = [f"Brings in upstream [{state['upstream_tag']}]({upstream}). Our own changes are kept."]
    if state["action"] == "release_only":
        lines = [f"Publishes upstream [{state['upstream_tag']}]({upstream}), which was merged by hand."]
    lines.append("")
    lines.append("Published automatically by the fork-sync workflow after the repo's checks passed.")
    return "\n".join(lines)


def run(state, config):
    mode = config["release"]["mode"]
    if not state.get("pushed") or mode == "branch_only" or not state.get("release_tag"):
        return state
    repo = os.environ["GITHUB_REPOSITORY"]
    tag = state["release_tag"]
    if mode == "github_release":
        run_cmd(["gh", "api", f"repos/{repo}/releases", "-X", "POST",
                 "-f", f"tag_name={tag}", "-f", f"target_commitish={state['result_sha']}",
                 "-f", f"name={tag}", "-f", f"body={release_notes(state, config)}"])
    elif mode == "dispatch_workflow":
        git("tag", tag, state["result_sha"])
        git("push", "origin", f"refs/tags/{tag}")
        run_cmd(["gh", "api", f"repos/{repo}/actions/workflows/{config['release']['workflow']}/dispatches",
                 "-X", "POST", "-f", f"ref={tag}"])
    else:
        raise RuntimeError(f"unknown release.mode {mode}")
    state["released"] = True
    log(NAME, f"released {tag}")
    return state
