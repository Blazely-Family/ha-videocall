"""Node: commit as the GitHub Actions bot.

What it does:
    Sets git's user name and email for this checkout so the merge and
    version commits are clearly made by automation, not a person.

Inputs (state):  nothing.
Inputs (config): none
Outputs (state): unchanged.
"""
from common import git

NAME = "set_git_identity"


def run(state, config):
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    return state
