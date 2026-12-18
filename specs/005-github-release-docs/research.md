# Research & Packaging Decisions: 005-github-release-docs

**Feature**: `005-github-release-docs` | **Date**: 2026-12-18

## 1. License & Educational Disclaimer

- **Decision**: Place standard MIT License text (`Copyright (c) 2026 Ezenitac-AiService`) in `LICENSE` with a clearly separated Educational / AS-IS / No-Maintenance notice at the bottom of `LICENSE` and in `README.md`.
- **Rationale**: Keeps GitHub's automated SPDX `MIT` license detector working while clearly communicating educational purpose and no ongoing maintenance/support.

## 2. Public Documentation Hygiene

- **Decision**: Enforce via automated `pytest` (`tests/unit/test_release_docs.py`) that `README.md`, `LICENSE`, `docs/PROJECT_OVERVIEW.md`, and `docs/VERIFICATION_AND_AUDIT.md`:
  1. Exist and are non-empty.
  2. Have zero broken relative Markdown links (`[text](path)`).
  3. Contain zero personal absolute paths (`/Users/dev/`) and zero secret patterns (`nvapi-`).
- **Rationale**: Prevents accidental local path or credential leakage in a public GitHub repository.

## 3. Non-Destructive Commit Strategy

- **Decision**: Preserve the 4 existing pushed commits on `origin/main` (`f3dcd9c`, `c233fee`, `b0e7719`, `aa94b07`) and add 1–2 clean commits for release docs, license, and verification tests, then `git push origin main`.
