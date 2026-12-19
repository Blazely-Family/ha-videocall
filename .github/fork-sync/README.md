# Fork sync

Keeps this fork in step with its upstream repo's **releases**, without
anyone having to remember to check.

Every day (`.github/workflows/fork-sync.yml`):

1. Find the newest upstream release tag (plain `v1.2.3` only, no betas).
2. If it isn't merged yet, merge it. Files we rebuild anyway take
   upstream's copy; any other conflict stops the run.
3. Write our fork version (e.g. `4.69.2-blazely.1`), rebuild bundles, run
   the repo's checks.
4. All good: push to the branch, tag it and publish a release, so Home
   Assistant shows it as an update. Nothing installs by itself.
5. Not good: nothing is pushed or released; an issue titled
   `Upstream sync: vX needs a hand merge` is opened and assigned. Once the
   release is merged by hand, the next run publishes it and closes the issue.

Run it by hand from the Actions tab ("Fork sync" > Run workflow); tick
*dry run* to try the merge without changing anything.

## How the code is laid out

| File | Job |
| --- | --- |
| `config.json` | Settings for this repo: upstream, branch, version format, build, checks, release mode |
| `pipeline.py` | Wiring only: which nodes run in which stage, in order |
| `nodes/common.py` | Shared helpers: run commands, read config/state, version strings |
| `nodes/issues.py` | Shared helpers: find, open and close sync issues |
| `nodes/set_git_identity.py` | Commit as the Actions bot |
| `nodes/find_upstream_release.py` | Newest upstream release; decide merge / release_only / none |
| `nodes/skip_if_issue_open.py` | Don't retry a release that already has an open issue |
| `nodes/neutralise_versions.py` | Reset our version lines so upstream's bump merges cleanly |
| `nodes/merge_upstream.py` | The merge itself |
| `nodes/stamp_version.py` | Write our next fork version |
| `nodes/rebuild_generated.py` | Rebuild bundled files (no tokens in reach) |
| `nodes/run_checks.py` | Run the repo's checks (no tokens in reach) |
| `nodes/export_result.py` | Pack the commits for the publish job |
| `nodes/import_result.py` | Unpack them in the publish job |
| `nodes/publish_branch.py` | Push to the branch |
| `nodes/publish_release.py` | Tag and release |
| `nodes/close_resolved_issues.py` | Close issues a newer merge has superseded |
| `nodes/report_failure.py` | Open the issue when something failed |
| `nodes/keep_schedule_alive.py` | Stop GitHub pausing the schedule after 60 quiet days |

Every node has the same shape: `run(state, config) -> state`, with its
inputs and outputs listed in its header comment.

## Config keys

- `upstream_repo`: `owner/name` of the repo we forked.
- `branch`: the branch HACS installs from.
- `version_format`: e.g. `{upstream}-blazely.{n}`; `tag_prefix` defaults to `v`.
- `version_files`: `[{path, pattern}]`, the regex's first group is the version.
- `generated_files`, `build_command`: bundles rebuilt after merging.
- `checks`: shell commands that must pass before anything is published.
- `release.mode`: `github_release`, `dispatch_workflow` (with `release.workflow`)
  or `branch_only`.
- `notify`: GitHub logins assigned to failure issues.
