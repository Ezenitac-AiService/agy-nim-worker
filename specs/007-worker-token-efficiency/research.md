# Research & Technical Decisions: 007-worker-token-efficiency

**Feature**: `007-worker-token-efficiency` | **Date**: 2026-12-18

## 1. Provider-Agnostic Profiles & Credential Isolation (`FR-008`)

- **Decision**: Extend `WorkerConfig` (`src/nim_worker/config.py`) with optional `profile: str`, `network_scope: Literal["loopback", "private_lan", "public_https"]` & `is_local: bool` (derived strictly from loopback OR explicit RFC 1918 CIDR `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` while rejecting link-local `169.254.0.0/16` / `fe80::/10`), `allow_private_lan_http: bool = False`, `max_tokens_cap: int | None`, `api_key_required: bool`, and `api_key_env: str | None`. Support named `profiles` map (`nim`, `groq`, `local`, `team_gpu`) + `active_profile` in `config.json` while keeping legacy flat `config.json` 100% backward-compatible.
- **Credential Domain Pinning**: In `credentials.py` / `core.py`, `NVIDIA_API_KEY` and `~/.config/nim-worker/api_key` are resolved **ONLY** when `base_url` hostname ends with `.nvidia.com` (or equals `integrate.api.nvidia.com`). Non-NIM profiles (including `local` loopback endpoints) use `api_key_env` if configured, or omit/dummy-skip auth when `api_key_required=False`.
- **Rationale**: Prevents accidental exfiltration of `NVIDIA_API_KEY` to third-party or local servers while letting 20 trainees practice on `nim` and graduate to `local` (Ollama/vLLM/llama.cpp/Strata) with one profile switch.
- **Alternatives Considered**: Trusting user-supplied `is_local` boolean (rejected: allows false audit logs or plaintext HTTP to remote hosts).

## 2. Integrity & Anti-Reward-Hacking Quality Gate (`FR-003`, `FR-004`)

- **Decision**: Introduce `src/nim_worker/quality_gate.py` (Python stdlib `ast`, `hashlib`, `re`, zero external dependencies) with two clearly separated tiers:
  1. **Hard-Fail Integrity Gate**:
     - SHA-256 snapshot of all `test_files` before and after target write + test execution (any mismatch → Hard-Fail).
     - Runner output invariant: for `pytest` commands, require `exit_code == 0`, `passed >= 1`, `failed == 0`, `errors == 0`, and `skipped == 0` (unless `allow_skipped=True`), blocking both exit-code-5 empty suites and runtime `pytest.skip()` injection. For non-Python runners (`npm test`, `go test`, `cargo test`), require `exit_code == 0` and non-empty output.
     - Python `.py` AST heuristic for LLM reward-hacking: block `os._exit`, `sys.exit`, `__import__`, `getattr(..., "_exit"/"exit"/"system")`, `pytest.skip` inside generated target code. Explicitly documented as anti-cheat heuristic, not an OS sandbox.
  2. **Non-Blocking Quality Summary (`QualityGateSummary`, `<= 1KB`)**:
     - Extracts up to 15 public symbols (`def`/`class` not starting with `_`, appending `... (+N more)`), unused import heuristic, float-on-money heuristic (`price`/`amount`/`total`/`tax` with float literal `* 0.`), `diff_stat`, `passed_tests`, `checkpoint_review_recommended`, and truncates error tails to `<= 300` chars + secret masking.
- **Rationale**: Gives the frontier agent everything needed to accept passing code without calling `read_file`, while flagging semantic risks for feature-level checkpoints.

## 3. Batch TDD Green Delegation (`FR-001`, `FR-002`)

- **Decision**: Add `run_tdd_batch(...)` in `src/nim_worker/core.py`, expose dedicated MCP tool `nim_tdd_batch` in `src/nim_worker/mcp_server.py`, and add `tdd-batch` CLI subcommand in `.agents/skills/nim-worker/scripts/nim_worker.py`.
- **Operational Bounds**: `1 <= len(tasks) <= 10` (recommended `2`–`4`), reject duplicate resolved `target_file` paths before execution, enforce `batch_timeout_seconds` (default `180.0s` — safe margin inside 5-min frontier prompt cache TTL, returning completed partial results cleanly on timeout), default `fail_fast=False` (`continue-on-error`) with optional `fail_fast=True`.
- **Rationale**: Collapses `N` frontier delegation turns into `1` MCP call (2 frontier LLM steps), eliminating 100k+ long-context cache-read multiplication.

## 4. Lightweight Guidance & Classroom Benchmark Kit (`FR-005`, `FR-006`, `FR-009`)

- **Decision**:
  - Trim `templates/GEMINI.md.template` and `.agents/skills/nim-worker/SKILL.md`: remove mandatory per-session `nim_status` startup call (run only on first setup or error), raise delegation threshold to `150+` lines (single file or batch total) / `10KB+` context / heavy retry logs, prioritize `nim_tdd_batch` (`180s` timeout), explicitly route small edits & architecture/debugging to frontier solo, and prohibit `read_file` on passing worker output.
  - Extend `scripts/token_audit.py` with `simulate_long_context_batch(..., cache_ttl_expired=False)`, `find_break_even_output_tokens(...)`, and `--long-context-batch` + `--markdown-out` to generate `specs/007-worker-token-efficiency/efficiency-benchmark-report.md` deterministically offline, plus 1 approval-gated live `agy` 3-task batch A/B cross-validation.
