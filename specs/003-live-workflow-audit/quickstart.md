# Quickstart & Execution Guide: 003-live-workflow-audit

**Feature**: `003-live-workflow-audit` | **Date**: 2026-12-18

## 1. Offline Quality Judge Verification (Before Live Calls)

```bash
.venv/bin/pytest -q tests/unit/test_audit_quality.py
```

## 2. Approval-Gated Pilot Execution (`/Users/dev/DEV/nim-pilot-app/`)

After explicit user approval:
1. Initialize `case-01-speckit-tdd`, `case-02-model-benchmark`, `case-03-exception-stress` under `/Users/dev/DEV/nim-pilot-app/` using `scripts/init-project.sh`.
2. Run MCP & Skill Spec Kit TDD flow (`case-01`), 3-model benchmark (`case-02`), and 6 exception stress cases (`case-03`).
3. Score generated code with `scripts/audit_quality.py` + frontier `git diff` review.
4. Generate `specs/003-live-workflow-audit/audit-report.md` and audit `usage.jsonl` for zero secret leakage.
