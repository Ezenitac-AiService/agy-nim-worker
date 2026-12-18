# Data Model (Documentation Structure): 008-classroom-lab-guide

**Feature**: `008-classroom-lab-guide` | **Date**: 2026-12-18

## 1. LabStage

| Element | Type | Required Content |
|---|---|---|
| `stage_id` | `str` | Stage 0 (Setup) through Stage 7 (Converge & Profile Switch) |
| `goal` | `str` | Clear trainee objective |
| `input_example` | `str` | Copy-pasteable CLI command or `/speckit-*` prompt |
| `expected_artifacts` | `list[str]` | Files created/updated in the trainee workspace |
| `verification_check` | `str` | Exact command or UI signal confirming stage success |

## 2. WorkerInvocationPath

| Element | Type | Required Content |
|---|---|---|
| `mode` | `Literal["auto_mcp", "manual_skill_cli", "frontier_solo"]` | Execution path |
| `trigger_condition` | `str` | `>=150` lines / 2–4 batch / `>=10KB` context vs `<150` lines / debugging |
| `proof_signals` | `list[str]` | `nim_tdd_batch` call, `<=1KB quality_gate`, `total_worker_tokens`, `usage.jsonl` |
