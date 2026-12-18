# Quickstart: 007-worker-token-efficiency

**Feature**: `007-worker-token-efficiency` | **Date**: 2026-12-18

```bash
# 1. Offline TDD verification (quality gate, profiles, batch delegation, long-context audit)
.venv/bin/pytest -q tests/unit/test_quality_gate.py tests/unit/test_profiles.py tests/unit/test_tdd_batch.py tests/unit/test_token_audit.py

# 2. Generate classroom comparison report (offline, deterministic, zero API calls)
.venv/bin/python scripts/token_audit.py \
  --case04-dir /Users/dev/DEV/nim-pilot-app/case-04-deep-eval/deep/qwen4/non_reasoning \
  --long-context-batch \
  --markdown-out specs/007-worker-token-efficiency/efficiency-benchmark-report.md

# 3. Full offline regression suite
.venv/bin/pytest -q
```
