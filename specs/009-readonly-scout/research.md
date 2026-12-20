# Research & Technical Decisions: 009-readonly-scout

**Feature**: `009-readonly-scout` | **Date**: 2026-12-20

## 1. Zero-Dependency v0.1 Core + Existing `.venv` v0.2 MCP Adapter

- **Decision**: Implement `.agents/skills/readonly-scout/scripts/{security.py, tools.py, scout.py}` strictly using **Python 3.11+ stdlib only** (0 external pip dependencies, ~350–450 LOC target). Keep `scout.py` decoupled into 3 pure dict-returning functions (`run_explore`, `run_log_summary`, `run_status`) with zero `stdout` writes (logs/warnings go to `usage.jsonl` or `stderr`).
- **v0.2 Adapter**: Wrap those 3 pure functions in `mcp/readonly_scout_server.py` (~65 lines) using `MCPServer` (from `mcp.server.mcpserver` with fallback to `mcp.server`), `str`/`int` primitive signatures, `asyncio.to_thread`, `mcp.run(transport="stdio")`, `TOTAL_DEADLINE_SEC = 120 < timeoutSeconds = 150`, and `type(exc).__name__` exception masking. Reuse existing `.venv` (`mcp 2.3.0`) for offline tests; gate global `~/.gemini/config/mcp_config.json` registration on v0.1 A/B Go approval.

## 2. Hardened Read-Only Tool Loop & `log_extract`

- **`glob`**: `repo_root`-confined (`realpath`, blocks `..` & external symlinks), default excludes `.git/`, `node_modules/`, `.venv/`, `__pycache__/`, `dist/`, `build/`, and sensitive patterns; caps at **150 paths / 8KB**.
- **`rg`**: `shell=False`, `--no-config`, `--color=never --line-number --no-heading --max-count 20 --max-filesize 512K --max-columns 250`, rejects `subpath` and `file_glob` starting with `-` or containing control chars, injects fixed sensitive-file exclusion `--glob` entries, places `pattern` and `subpath` strictly after `--`; caps at **80 lines / 12KB**; handles missing `rg` with `RG_NOT_INSTALLED`.
- **`read_lines`**: regular files inside `repo_root` only, rejects binary NUL bytes, 1-based `<= 200` lines / **12KB**, `errors="replace"`.
- **`log_extract`**: collapses `>= 3` repeated lines, extracts error anchors (`Traceback (most recent call last)`, `AssertionError`, `SyntaxError`, `ModuleNotFoundError`, `TypeError`, `ERROR`, `FATAL`, `FAIL`, `panic:`, `error[E`, `BUILD FAILED`) with `±2` lines context, merges header (15 lines) + tail (30 lines), caps at **~14KB**.

## 3. Single Wall-Clock Budget & Security Controls

- **Budget Invariant**: `lock_wait (<=15s, fcntl.LOCK_EX | LOCK_NB polling) ⊂ total_deadline_sec (120s) < client_timeout (150s)`. Stop issuing new tool calls when remaining `<= 5s` and return partial evidence + `deadline_exceeded: true`.
- **Redirect Block**: Custom `urllib.request.HTTPRedirectHandler` returning `None` from `redirect_request()`, catching `HTTPError` with `300 <= code < 400` and mapping deterministically to `REDIRECT_BLOCKED`.
- **Nonce Boundary**: `secrets.token_hex(6)` -> `<untrusted_scout_{nonce}>...</untrusted_scout_{nonce}>`, scrubbing matching tags and `</untrusted_scout_` inside the body.
- **Secret Scrubbing**: Block sensitive filenames + regex scrub (`nvapi-`, `sk-`, `AIza`, `AKIA`, `ghp_`, `xoxb-`, `Bearer `, `PRIVATE KEY`, `postgres://`, `mysql://`, `mongodb://`, `redis://`) before every `nim-cloud` outbound turn.
- **Profile Separation**: `local` (`127.0.0.1`/`localhost` or strict RFC 1918 CIDR with `allow_private_lan_http=True`, blocking `169.254.0.0/16` link-local, `local.lock`) vs `nim-cloud` (`https://` only, `allow_external_send: true` required, `0600` `~/.config/readonly-scout/nim_api_key`, `nim-cloud.lock` + `1.6s` throttle). Zero automatic cross-fallback.
