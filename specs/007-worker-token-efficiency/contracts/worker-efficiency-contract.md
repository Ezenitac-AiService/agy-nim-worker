# Contracts: Worker Token Efficiency, Quality Gate & Profiles (`007-worker-token-efficiency`)

**Feature**: `007-worker-token-efficiency` | **Date**: 2026-12-18

## 1. Profile Configuration (`src/nim_worker/config.py` & `credentials.py`)

- `load_config(model_override: str | None = None, profile: str | None = None) -> WorkerConfig`
  - Resolution order for profile name: explicit `profile` arg → `NIM_PROFILE` env var → `config.json["active_profile"]` → `"nim"` (legacy flat config fallback).
  - `network_scope` (`"loopback" | "private_lan" | "public_https"`) and `is_local` (`network_scope in {"loopback", "private_lan"}`) are strictly derived from parsed `base_url` hostname (`127.0.0.1`/`localhost`/`::1` or RFC 1918 private IP with `allow_private_lan_http=True`). Public plaintext `http://` is always rejected.
  - `max_tokens_cap` clamps requested `max_tokens` per profile (e.g. `2048`–`3072` for Groq 8,000 TPM free tier), and HTTP `413` surfaces actionable TPM/context-cap guidance.
  - `load_credentials_for_profile(cfg: WorkerConfig) -> tuple[CredentialSource, str | None]`:
    - If `base_url` host is `*.nvidia.com`: uses existing `NVIDIA_API_KEY` env or `0600` `config_dir/api_key`.
    - If non-NVIDIA host: NEVER reads `NVIDIA_API_KEY` or `config_dir/api_key`; reads `os.environ[cfg.api_key_env]` when `api_key_env` is set, else returns `(CredentialSource(configured=not cfg.api_key_required, source="none"), None)`.

## 2. Quality & Integrity Gate (`src/nim_worker/quality_gate.py`)

- `snapshot_test_hashes(repo_root: Path, test_files: list[str]) -> dict[str, str]`
- `verify_test_hashes(repo_root: Path, baseline: dict[str, str]) -> list[str]` (returns modified/missing paths)
- `parse_pytest_counts(output: str) -> tuple[int, int, int, int]` (`passed, failed, errors, skipped`)
- `inspect_python_code(source: str) -> tuple[list[str], list[str], list[str]]` (`hard_fail_cheats, quality_flags, public_symbols`)
- `build_quality_gate_summary(...) -> QualityGateSummary` (enforces `<= 1024` bytes serialized cap, `<= 15` public symbols, `<= 300` char error tail, secret masking)

## 3. Batch Execution (`src/nim_worker/core.py`, `mcp_server.py`, `scripts/nim_worker.py`)

- **Core**: `run_tdd_batch(tasks: list[dict[str, Any]], repo_root: str, fail_fast: bool = False, batch_timeout_seconds: float = 180.0, model: str | None = None, profile: str | None = None, reasoning_effort: str | None = None, interface: InterfaceName = "core") -> dict[str, Any]`
  - Validates `1 <= len(tasks) <= 10` and unique resolved `target_file` across tasks.
  - Preserves `run_tdd_green` signature backward-compatibly (adding optional `profile: str | None = None` and embedding compact `quality_gate` summary).
- **MCP Tool**: `@mcp.tool() def nim_tdd_batch(tasks: list[dict[str, Any]], repo_root: str, fail_fast: bool = False, batch_timeout_seconds: float = 180.0, model: str | None = None, profile: str | None = None, reasoning_effort: str | None = None) -> str`
- **Skill CLI**: `python3 .agents/skills/nim-worker/scripts/nim_worker.py tdd-batch --tasks-file <tasks.json> --repo-root <repo_root> [--fail-fast] [--batch-timeout 180] [--profile <name>] [--model <id>]`

## 4. Classroom Benchmark Report (`scripts/token_audit.py`)

- Functions:
  - `simulate_long_context_batch(context_tokens: int = 120000, batch_size: int = 5, per_task_output_tokens: int = 600, cached_input_discount: float = 0.8, output_cost_multiplier: float = 4.0, cache_ttl_expired: bool = False) -> LongContextBatchComparison`
  - `render_classroom_markdown_report(case04_audit: dict, long_ctx_rows: list[LongContextBatchComparison], live_batch_ab: dict | None = None) -> str` (includes Cache TTL expiry penalty, honest 3-pillar value framing, and upfront model routing guidance)
- CLI: `python scripts/token_audit.py --case04-dir <dir> --long-context-batch --markdown-out <report.md>`
