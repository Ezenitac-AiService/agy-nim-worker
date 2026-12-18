# Research & Technical Decisions: agy-nim-worker

**Feature**: `001-nvidia-nim-worker` | **Date**: 2026-12-18

## 1. Python Runtime & Environment Isolation

- **Decision**: Use Python `3.12.13` (`/Users/dev/.local/bin/python3.12`) managed via `uv 0.14.0` (`/Users/dev/.local/bin/uv`) in a project-local `.venv` (`pyproject.toml`).
- **Rationale**: Empirical inspection showed system `/usr/bin/python3` is `3.9.6` without `mcp` or `pytest`, whereas `python3.12` (`3.12.13`) and `uv` (`0.14.0`) are already installed. Modern `mcp` SDK releases require Python `>=3.10`. Registering `mcp_config.json` with `.venv/bin/python -m nim_worker.mcp_server` guarantees `agy` launches the isolated runtime regardless of shell `PATH`.
- **Alternatives considered**: System Python 3.9.6 (rejected: incompatible with modern `mcp` SDK and pollutes global site-packages).

## 2. MCP Python SDK Version & Stdio Transport Safety

- **Decision**: Support both `mcp` SDK v2 (`from mcp.server.mcpserver import MCPServer`) and v1 (`from mcp.server.fastmcp import FastMCP`) via a thin compatibility wrapper. **Measured in `.venv`**: `mcp==2.3.0` (v2 `MCPServer` verified) on Python `3.12.13`. Configure all logging strictly to `sys.stderr` (or `usage.jsonl`), never `sys.stdout`.
- **Rationale**: 2025–2026 `mcp` SDK evolution renamed `FastMCP` to `MCPServer` in SDK v2. Stdio transport reserves `stdout` exclusively for JSON-RPC frames; any stray print or traceback on `stdout` breaks the host connection.
- **Alternatives considered**: Standalone `fastmcp` framework (rejected: unnecessary extra dependency when official `mcp` SDK suffices for 3 tools over stdio).

## 3. HTTP Client & Offline Mock Server

- **Decision**: Implement the NIM HTTP client using Python standard library `urllib.request` + `ssl` (or `httpx` if already pulled by `mcp`, wrapped behind a clean transport interface) and verify offline using `http.server.ThreadingHTTPServer` (HTTP and self-signed HTTPS) in tests.
- **Rationale**: Zero-dependency `urllib.request` + `ssl` keeps `worker_core` lightweight and easy to run even from standalone scripts, while `ThreadingHTTPServer` allows full end-to-end socket/TLS/header (`Retry-After`, HTTP 400/429/5xx) testing with zero external network calls.
- **Alternatives considered**: `requests` (rejected: extra dependency) or `unittest.mock` only (rejected: misses real HTTP header, timeout, and TLS behavior).

## 4. Multi-Process Concurrency & Rate-Limit Slot Reservation

- **Decision**: Use `fcntl.flock` on `~/.local/state/nim-worker/throttle.lock` (configurable via `NIM_STATE_DIR`) solely to read/update the next-allowed-call timestamp (`last_slot + min_interval`, default `2.0s` for 40 RPM headroom), then release the lock immediately before sleeping, executing HTTP I/O, or backing off on `Retry-After`.
- **Rationale**: Holding `flock` across network I/O or a 60s `Retry-After` would block all other `agy` app/CLI processes. Short-lived slot reservation serializes call cadence across processes without head-of-line blocking.
- **Alternatives considered**: Holding `flock` for the entire request (rejected: causes multi-minute stalls across concurrent `agy` app and CLI sessions).

## 5. Antigravity (`agy`) Skill & MCP Paths

- **Decision**: Place the workspace skill at `.agents/skills/nim-worker/SKILL.md` (YAML frontmatter `name` + `description`, with `scripts/nim_worker.py`), document global skill installation to `~/.gemini/config/skills/nim-worker/`, and merge the stdio MCP entry `"nim-worker"` (`command` + `args`) into `~/.gemini/config/mcp_config.json` (with timestamped backup and empty-file initialization).
- **Rationale**: Verified directly in `agy-customizations/docs/skills.md`, `agy-customizations/docs/mcp_servers.md`, `agy mcp --help` (`agy 1.5.32`), and local filesystem inspection (`~/.gemini/config/mcp_config.json` currently exists as a 0-byte file; `.agents/skills/` is the active workspace skill root).
- **Alternatives considered**: `~/.gemini/antigravity/skills/` (verified non-existent; `agy-customizations` specifies `~/.gemini/config/` for global discovery).

## 6. Remote NVIDIA NIM Models & Thinking Parameters

- **Decision**: Keep model ID unhardcoded (`NIM_MODEL` or `~/.config/nim-worker/config.json`). Support optional `reasoning_effort` / `chat_template_kwargs` in request payloads with automatic 1-time fallback (stripping those fields) on HTTP 400. Verify live `/v1/models` catalog only during user-approved smoke testing.
  - **Catalog candidates researched (2026-12)**: `z-ai/glm-5.3-flash` (320B/18B active MoE), `nvidia/nemotron-3-ultra-550b-a55b` (550B/55B active LatentMoE, up to 1M context), `qwen/qwen4-35b-a3b` (35B/3B active MoE). All support `chat_template_kwargs: {"enable_thinking": true}`. Exact live availability is confirmed after user approval via `GET /v1/models`.
- **Rationale**: NIM `/v1/models` mixes chat, reasoning, embedding, and guard models; failing fast when no model is configured prevents sending chat payloads to incompatible models.
- **Alternatives considered**: Hardcoding a specific model slug or auto-picking the first model from `/v1/models` (rejected: brittle and error-prone).
