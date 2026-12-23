"""Fork sync pipeline: the wiring. Runs the nodes of one stage in order.

What it does:
    Each node is a small module in nodes/ with a run(state, config) function
    that takes the run state (a dict) and returns it, updated. This file
    only lists which nodes run in which stage and passes the state along;
    all the work is in the nodes.

    Stages (each is a separate job in .github/workflows/fork-sync.yml):
      prepare  read-only token; runs upstream code (build, tests)
      publish  write token; runs no upstream code (push, tag, release, issue)

Usage:   python .github/fork-sync/pipeline.py prepare|publish
Inputs:  FORK_SYNC_OUT env var: folder holding state.json (+ sync.bundle)
         DRY_RUN=1 env var: stop before the publish stage changes anything
Outputs: FORK_SYNC_OUT/state.json, and "action"/"failure" lines on
         $GITHUB_OUTPUT for the workflow to read.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "nodes"))

from common import load_config, load_state, log, save_state  # noqa: E402
import close_resolved_issues  # noqa: E402
import export_result  # noqa: E402
import find_upstream_release  # noqa: E402
import import_result  # noqa: E402
import keep_schedule_alive  # noqa: E402
import merge_upstream  # noqa: E402
import neutralise_versions  # noqa: E402
import publish_branch  # noqa: E402
import publish_release  # noqa: E402
import rebuild_generated  # noqa: E402
import report_failure  # noqa: E402
import run_checks  # noqa: E402
import set_git_identity  # noqa: E402
import skip_if_issue_open  # noqa: E402
import stamp_version  # noqa: E402

STAGES = {
    "prepare": [
        set_git_identity,       # commit as the Actions bot
        find_upstream_release,  # newest upstream release -> merge / release_only / none
        skip_if_issue_open,     # don't retry a release that already has an open issue
        neutralise_versions,    # reset our version lines so upstream's bump merges cleanly
        merge_upstream,         # git merge; rebuilt files take upstream's copy
        stamp_version,          # write our next fork version
        rebuild_generated,      # rebuild bundles (no tokens)
        run_checks,             # repo's own tests/validators (no tokens)
        export_result,          # bundle the commits for the publish job
    ],
    "publish": [
        set_git_identity,
        import_result,          # load the prepared commits
        publish_branch,         # fast-forward the HACS branch
        publish_release,        # tag + release so HA shows an update
        close_resolved_issues,  # tidy issues the new merge supersedes
        report_failure,         # or open an issue if prepare failed
        keep_schedule_alive,    # stop GitHub pausing the schedule
    ],
}


def write_outputs(state):
    path = os.environ.get("GITHUB_OUTPUT")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(f"action={state.get('action', 'none')}\n")
        handle.write(f"failure={'true' if state.get('failure') else 'false'}\n")


def main(stage):
    out_dir = os.environ.get("FORK_SYNC_OUT", ".fork-sync-out")
    os.makedirs(out_dir, exist_ok=True)
    os.environ["FORK_SYNC_OUT"] = out_dir
    state_path = os.path.join(out_dir, "state.json")
    config = load_config()
    state = load_state(state_path)

    if stage == "publish" and os.environ.get("DRY_RUN") == "1":
        log("pipeline", f"dry run, would publish: {state}")
        return
    for node in STAGES[stage]:
        state = node.run(state, config)
        save_state(state_path, state)
    write_outputs(state)
    log("pipeline", f"{stage} done: action={state.get('action')} failure={bool(state.get('failure'))}")


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in STAGES:
        sys.exit("usage: pipeline.py prepare|publish")
    main(sys.argv[1])
