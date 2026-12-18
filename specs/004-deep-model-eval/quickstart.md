# Quickstart: 004-deep-model-eval

**Feature**: `004-deep-model-eval` | **Date**: 2026-12-18

## 1. Offline TDD Verification of `worker_core` Extensions

```bash
.venv/bin/pytest -q
```

## 2. Approval-Gated Stage 1 Screening & Stage 2 Deep Evaluation

After explicit user approval:
1. Run Stage 1 screening under `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/screening/`.
2. Run Stage 2 Top 5 deep evaluation (baseline, long-code, large-context, reasoning vs non-reasoning) under `/Users/dev/DEV/nim-pilot-app/case-04-deep-eval/deep/`.
3. Compile `specs/004-deep-model-eval/deep-eval-report.md` and audit `usage.jsonl`.
