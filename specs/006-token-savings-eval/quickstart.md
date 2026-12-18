# Quickstart: 006-token-savings-eval

**Feature**: `006-token-savings-eval` | **Date**: 2026-12-18

```bash
# 1. Offline TDD verification of token analyzer
.venv/bin/pytest -q tests/unit/test_token_audit.py

# 2. Run deterministic A/B audit on case-04 artifacts
.venv/bin/python scripts/token_audit.py --case04-dir /Users/dev/DEV/nim-pilot-app/case-04-deep-eval/deep/qwen4/non_reasoning
```
