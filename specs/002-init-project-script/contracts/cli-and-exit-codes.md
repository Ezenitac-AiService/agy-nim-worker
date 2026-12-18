# CLI Contract & Exit Codes: scripts/init-project.sh

**Feature**: `002-init-project-script` | **Date**: 2026-12-18

## 1. CLI Synopsis

```text
./scripts/init-project.sh TARGET_DIR [OPTIONS]
```

Options: `--test-cmd CMD`, `--test-dir DIR`, `--extra-secrets PAT1,PAT2`, `--skill-mode copy|symlink|skip`, `--local-only`, `--init-git`, `--skip-speckit`, `--dry-run`, `--non-interactive`, `--live-smoke`, `--help`.

## 2. Exit Codes

| Code | Meaning | Examples |
|---|---|---|
| `0` | Success (including lossless preservation with `.nim-worker-init/*.proposed` merge guides and non-fatal warnings) | Clean init, idempotent re-run, `--dry-run` preview |
| `1` | Invalid CLI arguments, forbidden `TARGET_DIR`, missing required arg in `--non-interactive`, or `--live-smoke` failure | `TARGET_DIR=/`, `$HOME`, `~/.gemini/...`, unknown flag, `--non-interactive` missing `--test-cmd` |
| `2` | Missing mandatory system dependency or missing `agy-nim-worker` source files | `git` or `python3` missing, `templates/` missing |

## 3. Staging Merge Format (`.nim-worker-init/`)

- `.nim-worker-init/<filename>.proposed`: Rendered target content ready for manual merge.
- `.nim-worker-init/MERGE_GUIDE.md`: Unified diff (`diff -u` / `difflib.unified_diff`) and step-by-step merge instructions (e.g. chaining `.git/hooks/pre-commit`, merging `core.hooksPath`, appending `constitution.md` TDD clause).
