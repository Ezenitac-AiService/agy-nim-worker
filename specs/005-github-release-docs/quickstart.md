# Quickstart: 005-github-release-docs

**Feature**: `005-github-release-docs` | **Date**: 2026-12-18

```bash
# 1. Verify release docs (existence, relative links, zero personal paths/secrets)
.venv/bin/pytest -q tests/unit/test_release_docs.py

# 2. Verify full offline regression suite
.venv/bin/pytest -q

# 3. Commit and push cleanly to origin/main
git status --short
```
