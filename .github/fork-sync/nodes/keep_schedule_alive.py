"""Node: stop GitHub switching off the daily schedule.

What it does:
    GitHub disables scheduled workflows in public repos after 60 days with
    no repo activity. Re-enabling the workflow through the API on every run
    resets that clock, so a quiet fork keeps being checked.

Inputs (state):  nothing.
Inputs (config): workflow_file (default "fork-sync.yml")
Outputs (state): unchanged.
"""
import os

from common import log, run as run_cmd

NAME = "keep_schedule_alive"


def run(state, config):
    workflow = config.get("workflow_file", "fork-sync.yml")
    code, out = run_cmd(["gh", "api", "-X", "PUT",
                         f"repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{workflow}/enable"], check=False)
    log(NAME, "schedule kept alive" if code == 0 else f"couldn't re-enable: {out.strip()[-300:]}")
    return state
