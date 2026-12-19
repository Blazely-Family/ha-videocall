"""Shared helpers for the fork-sync nodes.

What it does:
    Small tools every node uses: run a command, run git, read the repo's
    fork-sync config, read and write the run state, and work with version
    strings. No node logic lives here.

Inputs:  none of its own (functions take their own arguments).
Outputs: none of its own.
"""
import json
import os
import re
import subprocess
import sys

CONFIG_PATH = os.path.join(".github", "fork-sync", "config.json")

# Secrets that must never reach upstream code (npm install, build, tests).
TOKEN_VARS = ("GH_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN", "ACTIONS_ID_TOKEN_REQUEST_TOKEN")


def log(node, message):
    """Print one line to the run log, prefixed with the node's name."""
    print(f"[{node}] {message}", flush=True)


def run(cmd, check=True, shell=False, strip_tokens=False, cwd=None):
    """Run a command and return (exit code, combined output).

    strip_tokens=True removes GitHub tokens from the environment first, for
    anything that executes upstream code.
    """
    env = dict(os.environ)
    if strip_tokens:
        for name in TOKEN_VARS:
            env.pop(name, None)
    result = subprocess.run(
        cmd, shell=shell, cwd=cwd, env=env, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
    )
    if check and result.returncode != 0:
        sys.stderr.write(result.stdout)
        raise RuntimeError(f"command failed ({result.returncode}): {cmd}")
    return result.returncode, result.stdout


def git(*args, check=True):
    """Run git and return its output with surrounding whitespace removed."""
    _, out = run(["git", *args], check=check)
    return out.strip()


def load_config():
    """Read .github/fork-sync/config.json."""
    with open(CONFIG_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def load_state(path):
    """Read the run state passed between nodes (empty dict if none yet)."""
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def save_state(path, state):
    """Write the run state for the next node or job."""
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(state, handle, indent=2, sort_keys=True)


def parse_release_tag(tag):
    """Turn a plain release tag ("v1.2.3") into a tuple of ints, else None.

    Pre-releases ("v1.2.3-beta.1") and anything non-numeric return None, so
    only proper upstream releases are ever merged.
    """
    match = re.fullmatch(r"v?(\d+(?:\.\d+)*)", tag)
    if not match:
        return None
    return tuple(int(part) for part in match.group(1).split("."))


def fork_version_regex(version_format, upstream_version):
    """Regex matching our fork versions for one upstream version.

    version_format "{upstream}-blazely.{n}" and upstream "4.69.1" matches
    "4.69.1-blazely.3" and captures 3.
    """
    before, after = version_format.split("{n}")
    pattern = re.escape(before.replace("{upstream}", upstream_version)) + r"(\d+)" + re.escape(after)
    return re.compile(pattern)


def format_fork_version(version_format, upstream_version, n):
    """Build a fork version string, e.g. "4.69.1-blazely.1"."""
    return version_format.replace("{upstream}", upstream_version).replace("{n}", str(n))


def read_version(file_config):
    """Read the version string out of one version file using its regex."""
    with open(file_config["path"], encoding="utf-8") as handle:
        text = handle.read()
    match = re.search(file_config["pattern"], text)
    if not match:
        raise RuntimeError(f"version pattern not found in {file_config['path']}")
    return match.group(1)


def write_version(file_config, version):
    """Replace the version string in one version file (first match only)."""
    with open(file_config["path"], encoding="utf-8") as handle:
        text = handle.read()
    match = re.search(file_config["pattern"], text)
    if not match:
        raise RuntimeError(f"version pattern not found in {file_config['path']}")
    start, end = match.span(1)
    with open(file_config["path"], "w", encoding="utf-8") as handle:
        handle.write(text[:start] + version + text[end:])
