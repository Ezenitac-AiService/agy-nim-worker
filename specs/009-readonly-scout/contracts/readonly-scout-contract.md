# Contracts: readonly-scout v0.1 CLI & v0.2 MCP Adapter (`009-readonly-scout`)

**Feature**: `009-readonly-scout` | **Date**: 2026-12-20

## 1. v0.1 Pure Python Entrypoints (`.agents/skills/readonly-scout/scripts/scout.py`)

- **Stdlib-only constraint**: Zero external pip imports.
- **Zero `stdout` contamination**: Pure functions MUST NOT print to `stdout`.
  - `run_explore(profile: str, repo_root: str, question: str, scope: str = ".", max_turns: int = 5, total_deadline_sec: int = 120, project_allow_external_send: bool | None = None) -> dict`
  - `run_log_summary(profile: str, repo_root: str, log_path: str, question: str, max_turns: int = 2, total_deadline_sec: int = 120, project_allow_external_send: bool | None = None) -> dict`
  - `run_status(profile: str) -> dict`
- **CLI Subcommands**:
  - `python3 .agents/skills/readonly-scout/scripts/scout.py explore --profile <local|nim-cloud> --repo <path> --question "..." [--scope .] [--max-turns 5]`
  - `python3 .agents/skills/readonly-scout/scripts/scout.py log-summary --profile <local|nim-cloud> --repo <path> --log-path <path> --question "..." [--max-turns 2]`
  - `python3 .agents/skills/readonly-scout/scripts/scout.py status --profile <local|nim-cloud>`

## 2. v0.2 Thin MCP Adapter (`mcp/readonly_scout_server.py`)

- Uses `MCPServer("readonly-scout")` (`from mcp.server.mcpserver import MCPServer` with `mcp.server` fallback), primitive `str`/`int` parameters only, `asyncio.to_thread`, `TOTAL_DEADLINE_SEC = 120 < timeoutSeconds = 150`, `mcp.run(transport="stdio")`.
- Exposes:
  - `async def scout_explore(repo_root: str, question: str, profile: str = "local", scope: str = ".", max_turns: int = 5) -> str`
  - `async def scout_log_summary(repo_root: str, log_path: str, question: str, profile: str = "local", max_turns: int = 2) -> str`
  - `async def scout_status(profile: str = "local") -> str`
- Rejects invalid `profile` with `INVALID_PROFILE` JSON.
- Catches unexpected exceptions and returns `ADAPTER_ERROR` with `type(exc).__name__` ONLY (never `str(exc)`).

## 3. A/B Evaluation Sheet (`benchmarks/ab_tasks.md`)

- 6 tasks (2 unknown-location `explore`, 2 `200+`-line `log-summary`, 2 negative-control simple tasks).
- Clear Go / Pivot / Kill decision rubric.
