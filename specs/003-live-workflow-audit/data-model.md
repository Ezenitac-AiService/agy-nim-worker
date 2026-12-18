# Data Model: 003-live-workflow-audit

**Feature**: `003-live-workflow-audit` | **Date**: 2026-12-18

## 1. PilotProject

| Field | Type | Constraints |
|---|---|---|
| `case_id` | `str` | e.g., `"case-01-speckit-tdd"`, `"case-02-model-benchmark"`, `"case-03-exception-stress"` |
| `root_dir` | `Path` | Under `/Users/dev/DEV/nim-pilot-app/<case_id>` |
| `initialized_via` | `str` | `scripts/init-project.sh` command + flags |

## 2. ModelBenchmarkEntry

| Field | Type | Constraints |
|---|---|---|
| `model` | `str` | Verified NIM model ID |
| `interface` | `Literal["mcp", "skill"]` | Calling path |
| `task_level` | `Literal["simple", "intermediate"]` | Benchmark task tier |
| `passed` | `bool` | Tests passed within `<= 3` iterations |
| `iterations` | `int` | `1..3` |
| `duration_ms` | `int` | Elapsed milliseconds |
| `prompt_tokens` | `int` | Cumulative prompt tokens |
| `completion_tokens` | `int` | Cumulative completion tokens |
| `http_429_count` | `int` | Observed 429 retries |
| `empty_content_hit` | `bool` | Whether model returned empty `content` |
| `static_quality_score` | `int` | `0..100` from AST/static quality judge |
| `frontier_review_grade` | `Literal["A", "B", "C", "F"]` | Frontier `git diff` review grade |

## 3. AuditFinding

| Field | Type | Constraints |
|---|---|---|
| `id` | `str` | e.g., `AUD-001` |
| `category` | `str` | Workflow, Model, Exception, Security, Performance |
| `severity` | `Literal["CRITICAL", "HIGH", "MEDIUM", "LOW"]` | Impact level |
| `reproduction` | `str` | Exact command/input/case folder |
| `observed` | `str` | Actual behavior |
| `expected` | `str` | Expected behavior |
| `recommendation` | `str` | Actionable backlog item |
