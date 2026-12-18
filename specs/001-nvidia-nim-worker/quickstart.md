# Quickstart & Validation Guide: agy-nim-worker

**Feature**: `001-nvidia-nim-worker` | **Date**: 2026-12-18

## 1. Isolated Environment Setup (Python 3.12 + uv)

```bash
uv venv --python 3.12 .venv
uv pip install -e ".[dev]"
```

## 2. Offline Verification (No API Key / No Network)

All unit, integration, concurrency, and MCP/Skill contract parity tests run against a local mock HTTP/HTTPS server and temporary directories:

```bash
.venv/bin/pytest -q
```

Expected: 100% pass with zero occurrences of any mock API key in `stdout`, `stderr`, or temporary `usage.jsonl`.

## 3. Skill CLI Smoke Check (Offline Mock or Approved Live)

```bash
.venv/bin/python .agents/skills/nim-worker/scripts/nim_worker.py status
```

## 4. Non-Destructive MCP Registration (Requires User Approval)

1. Preview and back up `~/.gemini/config/mcp_config.json` (currently 0 bytes).
2. Run registration helper to merge `"nim-worker"` pointing to `.venv/bin/python -m nim_worker.mcp_server` without embedding any API key.
3. Verify existing MCP server entries (if any) remain intact.

## 5. Live NIM Smoke Validation (Requires User Approval)

1. Run `status` to confirm `GET /v1/models` succeeds with `~/.config/nim-worker/api_key` (`0600`) and select a verified coding model ID for `~/.config/nim-worker/config.json`.
2. Run a small dummy TDD task through both MCP (`nim_tdd_green`) and Skill CLI (`tdd-green`).
3. Confirm `.env.test` is rejected before any network call.
4. Confirm `pre-commit` hook template blocks commits when tests fail.
