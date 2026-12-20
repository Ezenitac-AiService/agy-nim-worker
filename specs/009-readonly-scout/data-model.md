# Data Model: 009-readonly-scout

**Feature**: `009-readonly-scout` | **Date**: 2026-12-20

## 1. ScoutProfile

| Field | Type | Constraints |
|---|---|---|
| `name` | `Literal["local", "nim-cloud"]` | No automatic cross-fallback |
| `endpoint` | `str` | `local`: loopback HTTP(S) or RFC 1918 HTTP with `allow_private_lan_http=True` (rejects `169.254.0.0/16`); `nim-cloud`: `https://` only |
| `model` | `str \| None` | Configured model ID |
| `allow_external_send` | `bool` | MUST be `True` for `nim-cloud` outbound transmission |
| `min_interval_sec` | `float` | `>= 0.0` (`1.6` default for `nim-cloud`, `0.0` for `local`) |
| `lock_path` | `str` | `~/.local/state/readonly-scout/{name}.lock` |
| `usage_log_path` | `str` | `~/.local/state/readonly-scout/{name}-usage.jsonl` |
| `max_total_deadline_sec` | `int` | `1..140`, default `120` |

## 2. ReadOnlyToolCall

| Field | Type | Constraints |
|---|---|---|
| `tool` | `Literal["glob", "rg", "read_lines"]` | Read-only whitelist only |
| `bytes` | `int` | `>= 0` (capped: `glob <= 8KB`, `rg/read_lines <= 12KB`) |
| `blocked` | `bool` | `True` if path escape, flag injection, or secret block triggered |

## 3. ScoutResult (Standard `stdout` JSON & pure `dict` return)

| Field | Type | Constraints |
|---|---|---|
| `ok` | `bool` | `True` on completed summary |
| `profile` | `Literal["local", "nim-cloud"]` | Active profile |
| `mode` | `Literal["explore", "log_summary", "status"]` | Execution mode |
| `model` | `str \| None` | Actual model ID used |
| `turns_used` | `int` | `0..5` (`explore`), `0..2` (`log_summary`), `0` (`status`) |
| `tool_calls` | `list[dict]` | List of `ReadOnlyToolCall` dicts |
| `elapsed_sec` | `float` | `>= 0.0` |
| `lock_wait_sec` | `float` | `0.0..15.0` |
| `deadline_exceeded` | `bool` | `True` when `total_deadline_sec` reached |
| `prompt_tokens` | `int` | Cumulative prompt tokens |
| `completion_tokens` | `int` | Cumulative completion tokens |
| `suspected_eos_truncation` | `bool` | `True` on empty/premature-EOS local response |
| `blocked_secret_items` | `int` | Count of masked/blocked secret matches |
| `error_code` | `str \| None` | `LOCK_TIMEOUT \| REDIRECT_BLOCKED \| RG_NOT_INSTALLED \| TOOL_CALL_UNSUPPORTED \| INVALID_TOOL_CALL \| EXTERNAL_SEND_BLOCKED \| INVALID_KEY_PERMS \| INVALID_PROFILE \| ADAPTER_ERROR \| None` |
| `untrusted_tag` | `str` | Random nonce tag `untrusted_scout_<12hex>` |
| `result` | `str` | Wrapped in `<{untrusted_tag}>\n...\n</{untrusted_tag}>` |
| `notice` | `str` | Fixed untrusted-data warning |
