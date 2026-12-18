# Research & Audit Design: 003-live-workflow-audit

**Feature**: `003-live-workflow-audit` | **Date**: 2026-12-18

## 1. Pilot Project Layout (`/Users/dev/DEV/nim-pilot-app/`)

- **Decision**: Organize `/Users/dev/DEV/nim-pilot-app/` into isolated, re-inspectable per-case directories initialized via `scripts/init-project.sh`:
  - `case-01-speckit-tdd/`: Full Spec Kit (`specify init` / `constitution` / `specify` / `plan` / `tasks`) + MCP `nim_tdd_green` + Skill `ask`/`tdd-green` + `pre-commit` commit flow.
  - `case-02-model-benchmark/`: Identical simple + intermediate TDD tasks run across `z-ai/glm-5.3-flash`, `nvidia/nemotron-3-ultra-550b-a55b`, and `qwen/qwen4-35b-a3b` (plus `/v1/models` fallback candidates if all 3 fail).
  - `case-03-exception-stress/`: Reproducible exception cases (self-healing on 2nd/3rd try, >3-try failure tail, unsupported `test_command`, `.env` & `repo_root` escape block, multi-file limitation, `pre-commit` block/pass).

## 2. Hybrid Code Quality Judge

- **Decision**: Combine a deterministic Python AST static checker (`src/nim_worker/quality_judge.py` or `scripts/audit_quality.py` — TDD-tested) with frontier (`agy`) `git diff` review.
- **Static Checks (0–100)**:
  - Valid Python syntax (`ast.parse`)
  - Type annotations on public functions/methods
  - Concise docstrings on public functions/classes
  - No leftover markdown fences (` ``` `) or conversational prose
  - No dangerous calls (`eval`, `exec`, `shell=True`)
- **Frontier Review**: Read `git diff` / `diff_stat` to evaluate edge-case handling, duplication, and over-engineering.

## 3. Reasoning-Model `max_tokens` / Empty `content` Pitfall

- **Decision**: Monitor `finish_reason` and empty `content` across all 3 models during `case-02-model-benchmark`. If a reasoning model exhausts `max_tokens=4096` in `reasoning_content` and returns empty `content`, record it as a `HIGH` `AuditFinding` with reproduction evidence.
