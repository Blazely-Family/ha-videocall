"""Node: put our version lines back to upstream's before merging.

What it does:
    Our fork stamps its own version (e.g. "4.69.1-blazely.2") into the same
    line upstream bumps on every release, so a plain merge would conflict on
    that one line every single time. This node first sets each version line
    to what upstream had at the last common point, so upstream's bump merges
    cleanly. stamp_version writes our own version again afterwards.

Inputs (state):  action, upstream_sha
Inputs (config): version_files (list of {path, pattern})
Outputs (state): unchanged (adds a commit when a line changed).
"""
import re

from common import git, log, read_version, write_version

NAME = "neutralise_versions"


def run(state, config):
    if state.get("action") != "merge" or not config.get("version_files"):
        return state
    base = git("merge-base", "HEAD", state["upstream_sha"])
    changed = []
    for file_config in config["version_files"]:
        base_text = git("show", f"{base}:{file_config['path']}", check=False)
        match = re.search(file_config["pattern"], base_text)
        if not match:
            log(NAME, f"{file_config['path']}: no version at the common point, left alone")
            continue
        if read_version(file_config) != match.group(1):
            write_version(file_config, match.group(1))
            git("add", file_config["path"])
            changed.append(file_config["path"])
    if changed:
        git("commit", "-m", "Fork sync: reset version lines to upstream's before merging")
        log(NAME, f"reset version in {', '.join(changed)}")
    return state
