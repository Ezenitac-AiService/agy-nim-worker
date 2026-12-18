# Research & Empirical Decisions: scripts/init-project.sh

**Feature**: `002-init-project-script` | **Date**: 2026-12-18

## 1. Exact Source Path Mapping (`agy-nim-worker`)

Verified directly against `/Users/dev/DEV/agy-nim-worker`:
- `templates/GEMINI.md.template` -> Target `GEMINI.md`
- `templates/constitution-tdd.md.template` -> Target `.specify/memory/constitution.md`
- `templates/pre-commit.template` -> Target `.git/hooks/pre-commit` (mode `0755`)
- `.agents/skills/nim-worker/` (`SKILL.md`, `scripts/nim_worker.py`) -> Target `.agents/skills/nim-worker/` (`copy`, `symlink`, or `skip`)
- `src/nim_worker/security.py` (`ALLOWED_RUNNERS`, `validate_test_command`) -> Imported by helper for exact whitelist compatibility checking
- `.venv/bin/python` -> Preferred Python runtime for `worker_core` import verification and `--live-smoke` (falls back to `PYTHONPATH=<repo>/src` + `python3`)

## 2. Literal Template Substitution & Path Safety

- **Decision**: Implement `scripts/init_helper.py` (invoked by `scripts/init-project.sh`) using Python `pathlib.Path.resolve()`, literal string replacement (`str.replace`), `difflib.unified_diff`, and `nim_worker.security.validate_test_command`.
- **Rationale**: Avoids `eval` and `sed` delimiter collisions when `--test-cmd`, `--test-dir`, or `--extra-secrets` contain `/`, `&`, `;`, spaces, or Korean characters.
- **Alternatives considered**: Pure `bash` + `sed` (rejected: fragile escaping and cannot import `nim_worker.security.ALLOWED_RUNNERS`).

## 3. Lossless, Idempotent Conflict Handling & Staging

- **Decision**: Existing files (`GEMINI.md`, `.specify/memory/constitution.md`, `.git/hooks/pre-commit`) are never overwritten. If content matches or contains `nim-worker:start` / `nim-worker:end` markers, report `already_applied`. Otherwise write `<target_dir>/.nim-worker-init/<name>.proposed` and append a `diff -u` + merge guide to `.nim-worker-init/MERGE_GUIDE.md`.
- **Rationale**: Keeps the target project clean while giving the user exact, copy-ready merge artifacts.
- **Alternatives considered**: Scattering `*.proposed` files next to every target file (rejected in Q2).

## 4. Test Pyramid & MCP + Spec Kit Verification

- **Decision**: Use `pytest 9.2.0` (already installed in `.venv/bin/pytest`; `bats` and `shellcheck` are not installed) with `subprocess` + `tmp_path` + stubbed `PATH` (`agy`, `specify`) across four layers:
  1. **Unit**: `init_helper.py` (path guardrails, literal substitution, `ALLOWED_RUNNERS` warning, idempotent marker block append, `unified_diff`).
  2. **Integration**: `init-project.sh` CLI modes (`--dry-run`, `copy`/`symlink`/`skip`, `core.hooksPath`, `--local-only`, broken symlink preservation, `0644` key warning with zero secret leakage, stubbed `agy`/`specify` exit codes).
  3. **E2E**: Create a brand-new temp project -> run `init-project.sh` -> verify Spec Kit + TDD workflow + invoke MCP `nim_tdd_green` (`nim_worker.mcp_server`) against offline `MockNimServer` to prove the implementation-only worker passes failing tests in the newly initialized project.
  4. **Acceptance**: Full SC-001–SC-005 verification (2x idempotency, space/Korean path safety, special-char `--test-cmd`, zero secret leakage).
