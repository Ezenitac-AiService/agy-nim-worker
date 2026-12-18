# Data Model: 007-worker-token-efficiency

**Feature**: `007-worker-token-efficiency` | **Date**: 2026-12-18

## 1. WorkerProfile (`src/nim_worker/config.py`)

| Field | Type | Constraints |
|---|---|---|
| `name` | `str` | Non-empty profile identifier (e.g. `"nim"`, `"groq"`, `"local"`, `"team_gpu"`) |
| `base_url` | `str` | Validated URL: `https://` for public hosts; `http://` allowed for loopback OR RFC 1918 private LAN iff `allow_private_lan_http == True` |
| `default_model` | `str \| None` | Optional model ID for this profile |
| `api_key_required` | `bool` | `True` for remote profiles by default; `False` allowed for loopback/private-LAN profiles |
| `api_key_env` | `str \| None` | Optional custom env var name for non-NIM profiles (e.g. `"GROQ_API_KEY"`; NEVER falls back to `NVIDIA_API_KEY` on non-`*.nvidia.com` hosts) |
| `min_interval_seconds` | `float` | `>= 0.0` (`2.0` default for NIM, `6.0`–`10.0` recommended for Groq free tier, `0.0` allowed for local/LAN) |
| `max_tokens_cap` | `int \| None` | Optional `>= 256` per-request completion token cap (clamps `max_tokens` for TPM-limited providers such as Groq 8,000 TPM) |
| `allow_private_lan_http` | `bool` | Default `False`; explicit opt-in required to allow plaintext `http://` to RFC 1918 private LAN IPs |
| `network_scope` | `Literal["loopback", "private_lan", "public_https"]` | **Read-only derived** from parsed `base_url` host via strict RFC 1918 CIDR (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`); link-local (`169.254.0.0/16`, `fe80::/10`) explicitly rejected |
| `is_local` | `bool` | **Read-only derived** (`network_scope in {"loopback", "private_lan"}`) |

## 2. BatchTaskItem (`src/nim_worker/core.py`)

| Field | Type | Constraints |
|---|---|---|
| `task_id` | `str` | Non-empty unique identifier within batch |
| `task_spec` | `str` | Non-empty task specification |
| `target_file` | `str` | Singular repo-relative path; MUST be unique across all items in a batch |
| `test_files` | `list[str]` | Non-empty list of repo-relative test paths |
| `test_command` | `str` | Whitelisted test command |
| `context_files` | `list[str] \| None` | Optional repo-relative context files (subject to sensitive-file blocking) |
| `max_tokens` | `int` | `>= 256`, default `4096` |

## 3. QualityGateSummary (`src/nim_worker/quality_gate.py`)

| Field | Type | Constraints |
|---|---|---|
| `passed` | `bool` | `True` only when Hard-Fail integrity & runner gates pass |
| `passed_tests` | `int` | `>= 1` for passing `pytest` runs (`0` triggers Hard-Fail) |
| `skipped_tests` | `int` | `0` required for passing `pytest` runs unless `allow_skipped=True` |
| `test_files_intact` | `bool` | `True` iff all `test_files` SHA-256 hashes match pre-run snapshot |
| `hard_fail_reasons` | `list[str]` | Empty when `passed == True`; lists tampering, 0-pass, skipped, or AST cheat reasons |
| `diff_stat` | `str` | Compact change summary (`<= 200` chars) |
| `public_symbols` | `list[str]` | Max `15` items (appends `"... (+N more)"` when truncated) |
| `warning_count` | `int` | `>= 0` (non-blocking quality signals) |
| `quality_flags` | `list[str]` | Non-blocking warnings (unused imports, float-money heuristic, etc.) |
| `checkpoint_review_recommended` | `bool` | `True` when `warning_count > 0` or `not passed` |
| `summary_bytes` | `int` | Serialized JSON size capped at `<= 1024` bytes (`1KB`) |

## 4. BatchExecutionReport (`src/nim_worker/core.py`)

| Field | Type | Constraints |
|---|---|---|
| `ok` | `bool` | `True` iff `failed_count == 0` and `timed_out == False` |
| `profile` | `str` | Active `WorkerProfile.name` |
| `is_local` | `bool` | Derived from active profile `base_url` |
| `total_tasks` | `int` | `1 <= total_tasks <= 10` |
| `passed_count` | `int` | `0 <= passed_count <= total_tasks` |
| `failed_count` | `int` | `0 <= failed_count <= total_tasks` |
| `skipped_count` | `int` | Tasks not run due to `fail_fast=True` or `batch_timeout_seconds` |
| `timed_out` | `bool` | `True` if `batch_timeout_seconds` exceeded |
| `fail_fast` | `bool` | Whether batch aborted on first failure |
| `total_worker_tokens` | `int` | Cumulative prompt + completion tokens across batch |
| `tasks` | `list[dict]` | Ordered per-task compact `QualityGateSummary` payloads (each `<= 1KB`, error tail `<= 300` chars, secret-masked) |

## 5. LongContextBatchComparison (`scripts/token_audit.py`)

| Field | Type | Constraints |
|---|---|---|
| `context_tokens` | `int` | `>= 100000` for long-context tier (also supports `~20000` short tier) |
| `batch_size` | `int` | `>= 2` (default `5`) |
| `per_task_output_tokens` | `int` | `>= 1` |
| `solo_per_task_weighted_cost` | `float` | Frontier solo executing N tasks sequentially |
| `solo_batched_weighted_cost` | `float` | Frontier solo executing N tasks in 1 batch |
| `worker_batched_weighted_cost` | `float` | Frontier + `nim_tdd_batch` (Zero Re-Read) |
| `savings_vs_solo_per_task_pct` | `float` | `(solo_per_task - worker_batched) / solo_per_task * 100` |
| `savings_vs_solo_batched_pct` | `float` | `(solo_batched - worker_batched) / solo_batched * 100` |
| `break_even_total_output_tokens` | `int` | Minimum batch output tokens where `worker_batched <= solo_batched` |
