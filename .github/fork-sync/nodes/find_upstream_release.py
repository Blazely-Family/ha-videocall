"""Node: find the newest upstream release and decide what this run should do.

What it does:
    Lists the upstream repo's tags, keeps proper releases only (v1.2.3, no
    -beta), and picks the highest. Then decides:
      - "merge"         the release isn't in our branch yet
      - "release_only"  it is merged (e.g. someone fixed a conflict by hand)
                        but we never published a fork release for it
      - "none"          nothing to do
    Upstream tags are fetched into refs/fork-sync/ so they never mix with
    our own tags.

Inputs (state):  nothing.
Inputs (config): upstream_repo, version_format, release.mode
Inputs (env):    FORK_SYNC_UPSTREAM_URL (optional, tests only: use this
                 git URL instead of github.com/<upstream_repo>)
Outputs (state): action, upstream_tag, upstream_version, upstream_sha
"""
import os

from common import fork_version_regex, git, log, parse_release_tag, run as run_cmd

NAME = "find_upstream_release"


def newest_release_tag(upstream_url):
    """Return the tag name of the highest plain release tag upstream."""
    listing = git("ls-remote", "--tags", "--refs", upstream_url)
    best = None
    for line in listing.splitlines():
        _, ref = line.split("\t")
        tag = ref.removeprefix("refs/tags/")
        version = parse_release_tag(tag)
        if version and (best is None or version > best[0]):
            best = (version, tag)
    if best is None:
        return None
    return best[1]


def already_released(config, upstream_version):
    """True if one of our tags is a fork release of this upstream version."""
    pattern = fork_version_regex(config["version_format"], upstream_version)
    for tag in git("tag", "--list").splitlines():
        if pattern.fullmatch(tag.removeprefix("v")):
            return True
    return False


def is_in_our_branch(sha):
    """True if the upstream commit is already part of our branch."""
    code, _ = run_cmd(["git", "merge-base", "--is-ancestor", sha, "HEAD"], check=False)
    return code == 0


def run(state, config):
    upstream_url = os.environ.get("FORK_SYNC_UPSTREAM_URL") or f"https://github.com/{config['upstream_repo']}"
    tag = newest_release_tag(upstream_url)
    if tag is None:
        log(NAME, "upstream has no release tags; nothing to do")
        state["action"] = "none"
        return state

    local_ref = f"refs/fork-sync/{tag}"
    git("fetch", "--no-tags", upstream_url, f"+refs/tags/{tag}:{local_ref}")
    sha = git("rev-parse", f"{local_ref}^{{commit}}")
    state.update(upstream_tag=tag, upstream_version=tag.removeprefix("v"), upstream_sha=sha)

    if not is_in_our_branch(sha):
        state["action"] = "merge"
    elif config["release"]["mode"] != "branch_only" and not already_released(config, state["upstream_version"]):
        state["action"] = "release_only"
    else:
        state["action"] = "none"
    log(NAME, f"newest upstream release {tag}: action = {state['action']}")
    return state
