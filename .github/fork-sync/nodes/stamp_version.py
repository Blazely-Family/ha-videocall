"""Node: work out our next fork version and write it into the version files.

What it does:
    Picks the version for this release from the upstream version and the
    repo's version_format, e.g. upstream 4.69.2 -> "4.69.2-blazely.1".
    The number after the upstream part is one more than our highest tag for
    that upstream version, or the number already in the version file if
    that's higher (a hand bump that was never released).

Inputs (state):  action, failure, upstream_version
Inputs (config): version_format, tag_prefix (default "v"), version_files,
                 release.mode
Outputs (state): new_version, release_tag (adds a commit when files change)
"""
from common import (fork_version_regex, format_fork_version, git, log,
                    read_version, write_version)

NAME = "stamp_version"


def highest_tagged_number(pattern, prefix):
    best = 0
    for tag in git("tag", "--list").splitlines():
        match = pattern.fullmatch(tag.removeprefix(prefix))
        if match:
            best = max(best, int(match.group(1)))
    return best


def highest_file_number(pattern, version_files):
    best = 0
    for file_config in version_files:
        match = pattern.fullmatch(read_version(file_config))
        if match:
            best = max(best, int(match.group(1)))
    return best


def run(state, config):
    if state.get("action") not in ("merge", "release_only") or state.get("failure"):
        return state
    if config["release"]["mode"] == "branch_only":
        return state
    prefix = config.get("tag_prefix", "v")
    version_files = config.get("version_files", [])
    pattern = fork_version_regex(config["version_format"], state["upstream_version"])
    number = max(highest_tagged_number(pattern, prefix) + 1,
                 highest_file_number(pattern, version_files), 1)
    version = format_fork_version(config["version_format"], state["upstream_version"], number)

    for file_config in version_files:
        write_version(file_config, version)
        git("add", file_config["path"])
    if git("diff", "--cached", "--name-only"):
        git("commit", "-m", f"Release {version}")
    state.update(new_version=version, release_tag=f"{prefix}{version}")
    log(NAME, f"release will be {state['release_tag']}")
    return state
