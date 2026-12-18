# Data Model: agy-nim-worker

**Feature**: `001-nvidia-nim-worker` | **Date**: 2026-12-18

## 1. WorkerConfig

Represents runtime configuration resolved from defaults -> `~/.config/nim-worker/config.json` -> environment variables -> explicit call arguments.

| Field | Type | Default | Constraints / Validation |
|---|---|---|---|
| `base_url` | `str` | `"https://integrate.api.nvidia.com/v1"` | Must be `https://` (or `http://127.0.0.1` / `localhost` in test mode); trailing slash stripped |
| `model` | `str \| None` | `None` | Required for `ask` and `tdd-green`; optional for `status` |
| `timeout_seconds` | `float` | `60.0` | `> 0` |
| `min_interval_seconds` | `float` | `2.0` | `>= 0.0` (40 RPM headroom) |
| `max_http_retries` | `int` | `3` | `0..5` |
| `max_tdd_iterations` | `int` | `3` | `1..5` |
| `test_timeout_seconds` | `float` | `120.0` | `> 0` |
| `state_dir` | `Path` | `~/.local/state/nim-worker` | Overridable via `NIM_STATE_DIR` for isolated tests |
| `config_dir` | `Path` | `~/.config/nim-worker` | Overridable via `NIM_CONFIG_DIR` for isolated tests |

## 2. CredentialSource

Represents the resolved API key state without ever exposing the raw secret in serialized output.

| Field | Type | Constraints / Validation |
|---|---|---|
| `configured` | `bool` | `True` only if non-empty key loaded and permissions valid |
| `source` | `Literal["env", "file", "none", "invalid_permissions"]` | Priority: `NVIDIA_API_KEY` env -> `config_dir/api_key` |
| `key_file_path` | `str \| None` | Path checked when source is `file` or `invalid_permissions` |
| `key_file_mode` | `str \| None` | Octal permission string (e.g. `"0o600"`); anything wider than `0o600` (`mode & 0o177 != 0`) is rejected |
| `error` | `str \| None` | Human-readable error (e.g., `chmod 600` instruction), masked of any secret |

**Internal-only**: `_secret_value: str | None` (excluded from `repr`, `str`, JSON, and logs; registered with secret masker).

## 3. UsageRecord

Appended as one JSON line per remote NIM call (or final operation summary) to `state_dir/usage.jsonl`.

| Field | Type | Constraints |
|---|---|---|
| `timestamp` | `str` | ISO-8601 UTC timestamp |
| `interface` | `Literal["mcp", "skill", "core"]` | Calling interface |
| `operation` | `Literal["status", "ask", "tdd-green"]` | Operation name |
| `model` | `str \| None` | Model ID used (or `null` for `status`) |
| `success` | `bool` | Operation outcome |
| `retries` | `int` | Number of HTTP retries performed |
| `http_status` | `int \| None` | Last HTTP status code |
| `duration_ms` | `int` | Elapsed milliseconds |
| `prompt_tokens` | `int \| None` | From API `usage.prompt_tokens` if present |
| `completion_tokens` | `int \| None` | From API `usage.completion_tokens` if present |

**Forbidden fields**: `api_key`, `prompt`, `messages`, `source_code`, `file_contents`.

## 4. Operation Results (Shared MCP & Skill JSON Contract)

### 4.1 `StatusResult`
- `ok: bool`
- `endpoint: str`
- `endpoint_reachable: bool`
- `auth_configured: bool`
- `auth_source: str`
- `key_file_mode: str | None`
- `configured_model: str | None`
- `available_models_count: int | None`
- `available_models_sample: list[str]` (up to 10 IDs)
- `error: str | None`

### 4.2 `AskResult`
- `ok: bool`
- `model: str | None`
- `output_path: str | None`
- `content: str | None` (only populated when `output_path` is omitted)
- `summary: str`
- `prompt_tokens: int | None`
- `completion_tokens: int | None`
- `duration_ms: int`
- `retries: int`
- `error: str | None`

### 4.3 `TddGreenResult`
- `ok: bool`
- `passed: bool`
- `model: str | None`
- `target_file: str`
- `iterations: int` (1..3)
- `http_retries: int`
- `diff_stat: str` (`git diff --stat -- <target_file>` or `new file: <target_file> (N lines)`)
- `prompt_tokens: int`
- `completion_tokens: int`
- `duration_ms: int`
- `last_error_tail: str | None` (only when `passed == False`, truncated tail of last test failure)
- `error: str | None` (for security/validation/remote fatal errors)
