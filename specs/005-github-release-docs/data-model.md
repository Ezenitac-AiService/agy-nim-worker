# Data Model: 005-github-release-docs

**Feature**: `005-github-release-docs` | **Date**: 2026-12-18

## 1. ReleaseDocument

| Field | Type | Constraints |
|---|---|---|
| `path` | `Path` | One of `README.md`, `LICENSE`, `docs/PROJECT_OVERVIEW.md`, `docs/VERIFICATION_AND_AUDIT.md` |
| `required_sections` | `list[str]` | Must be present in document |
| `relative_links_valid` | `bool` | Every local Markdown link resolves to an existing file |
| `clean_of_personal_paths` | `bool` | Zero `/Users/dev/` or `nvapi-` occurrences |

## 2. ReleaseAuditCheck

| Field | Type | Constraints |
|---|---|---|
| `docs_verified` | `bool` | All 4 `ReleaseDocument` checks pass |
| `pytest_passed` | `bool` | Full `.venv/bin/pytest -q` passes 100% |
| `git_clean_and_pushed` | `bool` | Clean working tree and synced with `origin/main` |
