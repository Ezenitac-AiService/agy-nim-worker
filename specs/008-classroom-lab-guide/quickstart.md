# Quickstart: 008-classroom-lab-guide

**Feature**: `008-classroom-lab-guide` | **Date**: 2026-12-18

```bash
# 1. Verify release & lab guide documentation tests (links, required sections, secret/path hygiene)
.venv/bin/pytest -q tests/unit/test_release_docs.py

# 2. Verify full offline regression suite
.venv/bin/pytest -q
```
