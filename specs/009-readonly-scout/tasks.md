# Tasks: 최소형 읽기 전용 탐색·로그 요약 서브에이전트 (`009-readonly-scout`)

**Input**: Design documents from `/specs/009-readonly-scout/`
**Prerequisites**: `plan.md`, `spec.md`, `research.md`, `data-model.md`, `contracts/readonly-scout-contract.md`, `quickstart.md`
**Constitution Gates**: I (TDD 필수 — `[TEST]` Red → `[IMPL]` Green), II (오프라인 모의 검증 우선), IV (비파괴·승인 원칙 — 전역 `mcp_config.json` 등록 및 실환경 호출 전 승인 게이트), V (시크릿 `0600` & 마스킹), VI (경로 격리·인젝션·리다이렉트 차단), XI (`local`/`nim-cloud` 무폴백 분리 & RFC 1918 CIDR)

---

## Phase 1: v0.1 Stdlib-Only Core (`security.py`, `tools.py`, `scout.py`) — Offline TDD (Priority: P1) 🎯 MVP

**Goal**: Implement the zero-pip-dependency read-only Skill (`explore`, `log-summary`, `status`) with autonomous `glob`/`rg`/`read_lines` loop, `log_extract`, single `120s` wall-clock budget (`LOCK_NB` `<=15s`), OWASP security controls, and strict `local` vs `nim-cloud` profile separation.

- [X] T001 [TEST] [US1] [US2] [US3] Create failing offline tests in `tests/unit/test_scout_offline.py` using local mock HTTP server + `tmp_path` covering: `glob`/`rg`/`read_lines` multi-turn autonomous loop & forced summary at `max_turns`; `..`/abs/symlink escape blocks; `rg` `-e`/`--pre` & `file_glob` `-`-prefix injection blocks + sensitive-file exclusion; `nim-cloud` secret scrubbing (`nvapi-`, `sk-`, `postgres://`) before next turn; missing `allow_external_send` reject (`EXTERNAL_SEND_BLOCKED`); `0644` key reject (`INVALID_KEY_PERMS`); `302` redirect block (`REDIRECT_BLOCKED`); random nonce tag & closing-tag replacement; `log_extract` dedup + middle `AssertionError`/`Traceback` preservation + external `log_path` lookup isolation; `LOCK_NB` `lock_wait <= 15s` + `total_deadline` partial return (`deadline_exceeded=True`); `429+Retry-After`; `tools` HTTP 400 (`TOOL_CALL_UNSUPPORTED`); empty response (`suspected_eos_truncation=True`); `usage.jsonl` zero secret/raw-question leakage; and zero external pip imports; confirm Red failure with `.venv/bin/pytest -q tests/unit/test_scout_offline.py`
- [X] T002 [IMPL] [US3] Implement `.agents/skills/readonly-scout/scripts/security.py` (stdlib only): `resolve_repo_path`, `validate_endpoint_url` (loopback HTTP(S), strict RFC 1918 CIDR opt-in blocking `169.254.0.0/16`, `nim-cloud` HTTPS only), `is_sensitive_filename`, `scrub_secrets`, `wrap_untrusted_nonce` (`secrets.token_hex(6)` + tag replacement), `NoRedirectHandler`, and `acquire_lock_nb` (`fcntl.LOCK_EX | LOCK_NB` polling) conforming to `data-model.md` (`ScoutProfile`) and `contracts/readonly-scout-contract.md`
- [X] T003 [IMPL] [US1] [US2] Implement `.agents/skills/readonly-scout/scripts/tools.py` (stdlib only): `tool_glob` (`<=150` paths / `8KB`), `tool_rg` (`shell=False`, `--no-config`, `--`, `file_glob` validation, fixed sensitive exclusions, `<=80` lines / `12KB`, `RG_NOT_INSTALLED` handling), `tool_read_lines` (regular file, no NUL bytes, `<=200` lines / `12KB`, `errors="replace"`), and `log_extract` (repeat collapse + error-anchor `±2` lines + header/tail merge, `<=14KB`) conforming to `data-model.md` (`ReadOnlyToolCall`) and `contracts/readonly-scout-contract.md`
- [X] T004 [IMPL] [US1] [US2] [US3] Implement `.agents/skills/readonly-scout/scripts/scout.py` (stdlib only): pure zero-`stdout` dict functions `run_explore`, `run_log_summary`, `run_status`, single `120s` wall-clock budget loop (`explore <= 5` turns, `log_summary <= 2` turns, `<= 4` calls/turn, dedup, `max_tokens=800`, `429`/`5xx` max 2 retries respecting `Retry-After`), separated `~/.config/readonly-scout/` & `~/.local/state/readonly-scout/{local,nim-cloud}-usage.jsonl` logging, and CLI subcommands (`explore`, `log-summary`, `status`) conforming to `data-model.md` (`ScoutResult`) and `contracts/readonly-scout-contract.md`; confirm Green with `.venv/bin/pytest -q tests/unit/test_scout_offline.py`

---

## Phase 2: Skill Docs, Example Config & 6-Task A/B Evaluation Sheet (Priority: P1)

- [X] T005 [IMPL] [US1] [US3] [US4] Create `.agents/skills/readonly-scout/SKILL.md` (<120 lines, 6 concise rules matching Agent Skills spec), `config.example.json` (`local` / `nim-cloud` separated example, zero secrets), and `benchmarks/ab_tasks.md` (6 tasks: 2 unknown-location `explore`, 2 `200+`-line `log-summary`, 2 negative-control simple tasks + Go/Pivot/Kill rubric) without modifying existing `templates/GEMINI.md.template`

---

## Phase 3: v0.2 Thin MCP Adapter (`mcp/readonly_scout_server.py`) — Offline TDD (Priority: P2)

**Goal**: Implement the thin ~65-line `MCPServer` stdio adapter wrapping `scout.py`'s 3 pure entrypoints using existing `.venv` (`mcp 2.3.0`), fully tested offline without touching global `~/.gemini/config/mcp_config.json`.

- [X] T006 [TEST] [US4] Create failing offline tests in `tests/unit/test_scout_mcp_adapter.py` covering: `MCPServer.list_tools()` returning 3 primitive-typed tools (`scout_explore`, `scout_log_summary`, `scout_status`) without `InvalidSignature`, `profile="invalid"` returning `INVALID_PROFILE`, simulated exception masking returning `type(exc).__name__` (never `str(exc)`), zero `stdout` contamination during `run_explore`, non-blocking `asyncio.to_thread` execution (`asyncio.sleep(0.1)` advances during mocked blocking call), and preservation of `<untrusted_scout_*>` nonce wrapping; confirm Red failure with `.venv/bin/pytest -q tests/unit/test_scout_mcp_adapter.py`
- [X] T007 [IMPL] [US4] Implement `mcp/readonly_scout_server.py` (~65–70 lines, `MCPServer("readonly-scout")`, `scout_explore`/`scout_log_summary`/`scout_status` `str`/`int` params, `asyncio.to_thread`, `TOTAL_DEADLINE_SEC = 120`, `mcp.run(transport="stdio")`, `type(exc).__name__` masking) conforming to `contracts/readonly-scout-contract.md`; confirm Green with `.venv/bin/pytest -q tests/unit/test_scout_mcp_adapter.py`

---

## Phase 4: Full Offline Regression & Hygiene Check

- [X] T008 [US1] [US2] [US3] [US4] Verify zero secret/local-path leaks in all new files, verify existing `src/nim_worker/` and `templates/GEMINI.md.template` are unchanged, and run full offline regression suite `.venv/bin/pytest -q`

---

## ⛔ APPROVAL CHECKPOINT (Constitution Principle IV)

> **STOP BEFORE LIVE SMOKE / GLOBAL MCP REGISTRATION**: Running live `local` (port 8080) or `nim-cloud` smoke checks, executing the 6-task A/B evaluation (`benchmarks/ab_tasks.md`), or merging `readonly-scout` into global `~/.gemini/config/mcp_config.json` requires explicit user approval after offline tests pass.

---

## Dependencies & Execution Order

- **T001 (`[TEST]` Red)** → **T002 (`security.py`) → T003 (`tools.py`) → T004 (`scout.py` Green)** → **T005 (`SKILL.md`, `config.example.json`, `benchmarks/ab_tasks.md`)**.
- **T006 (`[TEST]` Red)** → **T007 (`mcp/readonly_scout_server.py` Green)** (depends on `T004`).
- **T008 (full offline regression & hygiene)** depends on `T004`, `T005`, `T007`.
