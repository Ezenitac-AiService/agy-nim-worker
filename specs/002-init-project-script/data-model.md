# Data Model: scripts/init-project.sh

**Feature**: `002-init-project-script` | **Date**: 2026-12-18

## 1. InitOptions

| Field | Type | Default | Validation / Constraints |
|---|---|---|---|
| `target_dir` | `Path` | Required | `realpath` checked; rejects empty, `/`, `$HOME`, `agy-nim-worker` itself, `~/.config/*`, `~/.gemini/*` |
| `test_cmd` | `str` | `"pytest -q"` (or prompted in TTY) | Checked against `nim_worker.security.ALLOWED_RUNNERS`; warns if unsupported |
| `test_dir` | `str` | `"tests"` | Literal-substituted into templates/summary |
| `extra_secrets` | `list[str]` | `[]` | Comma-separated patterns appended to `.gitignore`/`.git/info/exclude` marker block |
| `skill_mode` | `Literal["copy", "symlink", "skip"]` | `"copy"` | Controls `.agents/skills/nim-worker/` placement |
| `local_only` | `bool` | `False` | Targets `.git/info/exclude` instead of `.gitignore` |
| `init_git` | `bool` | `False` | Runs `git init` only if requested (or confirmed in TTY) |
| `skip_speckit` | `bool` | `False` | Skips `specify init --here --integration agy` |
| `dry_run` | `bool` | `False` | Zero filesystem mutations or external commands |
| `non_interactive` | `bool` | `False` | Fails with exit code `1` if required input missing |
| `live_smoke` | `bool` | `False` | Opt-in only; executes `nim_worker.py status` using `.venv/bin/python` |

## 2. FileActionOutcome

| Field | Type | Description |
|---|---|---|
| `target` | `str` | Relative path in target project |
| `status` | `Literal["created", "preserved_needs_merge", "already_applied", "skipped", "warning", "error"]` | Outcome category |
| `proposed_path` | `str \| None` | Path under `.nim-worker-init/` when `preserved_needs_merge` |
| `detail` | `str` | Human-readable summary or merge instruction |

## 3. SmokeCheckResult

| Field | Type | Description |
|---|---|---|
| `offline_passed` | `bool` | True when file existence, `bash -n`, `+x`, `py_compile`, and `worker_core` import succeed |
| `warnings` | `list[str]` | Non-fatal warnings (missing `agy`, `0644` key perms, non-whitelisted `--test-cmd`, empty test dir) |
| `live_status_ok` | `bool \| None` | Populated only when `--live-smoke` is set |
