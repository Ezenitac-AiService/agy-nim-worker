# Contracts: Quality Judge & Audit Report (`003-live-workflow-audit`)

**Feature**: `003-live-workflow-audit` | **Date**: 2026-12-18

## 1. Static Code Quality Judge (`scripts/audit_quality.py`)

- **Input**: Path to generated Python file (`Path`).
- **Output**: JSON object:
  - `syntax_ok: bool`
  - `has_type_hints: bool`
  - `has_docstrings: bool`
  - `no_markdown_fence: bool`
  - `no_dangerous_calls: bool`
  - `score: int` (`0..100`, 20 points each for the 5 deterministic checks above)
  - `notes: list[str]`

## 2. Final Audit Report (`specs/003-live-workflow-audit/audit-report.md`)

Must include:
1. Case inventory (`/Users/dev/DEV/nim-pilot-app/case-01..03`)
2. `ModelBenchmarkEntry` comparison table (3 models + any fallback candidates) & Primary/Excluded recommendation
3. 6-scenario Exception Stress Matrix (`FR-005`)
4. `AuditFinding` table (`CRITICAL`/`HIGH`/`MEDIUM`/`LOW`) & prioritized improvement backlog
5. Zero-secret verification statement
