---

description: "Actionable, TDD-first task list for GitHub public release documentation and cleanup"
---

# Tasks: GitHub 공개 저장소 패키징·문서화·릴리스 정비 (`005-github-release-docs`)

**Input**: Design documents from `/specs/005-github-release-docs/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/release-docs-contract.md`, `quickstart.md`

**Tests**: **MANDATORY (Constitution Principle I — TDD 필수)**. `tests/unit/test_release_docs.py` (`T001`) MUST be written and confirmed failing (Red) before authoring the release documents (`T002`–`T005`).

## Format: `[ID] [P?] [Story?] Description`

---

## Phase 1: Release Documentation Verification Test (TDD Red)

- [X] T001 [TEST] Write failing unit tests in `tests/unit/test_release_docs.py` validating `ReleaseDocument` (`path`, `required_sections`, `relative_links_valid`, `clean_of_personal_paths` per `data-model.md`) across `README.md`, `LICENSE`, `docs/PROJECT_OVERVIEW.md`, and `docs/VERIFICATION_AND_AUDIT.md`, plus `pyproject.toml` `README.md` reference and zero `nvapi-` secret strings

---

## Phase 2: User Story 1 — Entrypoint Docs (`LICENSE`, `README.md`)

- [X] T002 [P] [IMPL] [US1] Create `LICENSE` at repository root with standard MIT License (`2026 Ezenitac-AiService`) and Educational / AS-IS / No-Maintenance notice (`contracts/release-docs-contract.md`)
- [X] T003 [P] [IMPL] [US1] Create `README.md` at repository root covering project overview, Frontier/Worker split, directory structure, quickstart, MCP/Skill/`init-project.sh` usage, Top 5 model summary, `docs/` links, and MIT educational/AS-IS/no-maintenance notice (`contracts/release-docs-contract.md`)

---

## Phase 3: User Story 2 — Deep Documentation (`docs/`)

- [X] T004 [P] [IMPL] [US2] Create `docs/PROJECT_OVERVIEW.md` detailing architecture, `src/nim_worker/` module responsibilities, MCP/Skill contract parity, `scripts/init-project.sh` lossless/idempotent design, and 8 Constitution security/isolation boundaries
- [X] T005 [P] [IMPL] [US2] Create `docs/VERIFICATION_AND_AUDIT.md` compiling the 4-layer offline test pyramid (`69+` tests), live pilot audit (`AUD-001`–`AUD-004` + resolutions), Stage 1 (33 models) & Stage 2 (Top 5 long-code, large-context, reasoning vs non-reasoning) benchmark results, limitations, and backlog

---

## Phase 4: User Story 3 — Cleanup, Full Verification, Commit & Push

- [X] T006 [US3] Run `.venv/bin/pytest -q tests/unit/test_release_docs.py` and full offline suite `.venv/bin/pytest -q` (`ReleaseAuditCheck.docs_verified`, `ReleaseAuditCheck.pytest_passed` per `data-model.md`), and verify zero untracked/stray temporary files
- [X] T007 [US3] Commit changes non-destructively (preserving existing 4 commits on `origin/main`) and push to `origin/main` (`ReleaseAuditCheck.git_clean_and_pushed` per `data-model.md`)
