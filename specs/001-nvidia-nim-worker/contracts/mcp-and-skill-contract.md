# Interface Contracts: MCP Server & AGY Skill CLI

**Feature**: `001-nvidia-nim-worker` | **Date**: 2026-12-18

Both the stdio MCP server (`nim-worker`) and the AGY Skill CLI (`.agents/skills/nim-worker/scripts/nim_worker.py`) delegate to `nim_worker.core` and MUST produce identical JSON schemas, security rejections, and `usage.jsonl` entries.

## 1. `nim_status` / `nim_worker.py status`

- **Inputs**:
  - `model` (optional `str`): Override configured model check.
- **Output**: `StatusResult` JSON object.
- **Security**: Never includes API key or partial key prefix/suffix.

## 2. `nim_ask` / `nim_worker.py ask`

- **Inputs**:
  - `prompt` (`str`, required): Task or question prompt.
  - `repo_root` (`str`, required): Absolute or relative path to repository root.
  - `context_files` (optional `list[str]`): Paths relative to `repo_root` (or inside `repo_root`).
  - `output_path` (optional `str`): Path inside `repo_root` to write stripped response.
  - `model` (optional `str`): Overrides `NIM_MODEL` / `config.json`.
  - `reasoning_effort` (optional `str`): `"none" | "low" | "medium" | "high"`.
- **Pre-flight Validation**:
  1. `model` must be resolved (fail fast if unset).
  2. Every `context_files` and `output_path` must resolve inside `repo_root` (symlinks resolved).
  3. Every `context_files` path (and symlink target) must not match sensitive patterns (`.env*`, `*.pem`, `*.key`, `*secret*`, `*credential*`, `id_rsa*`, `id_ed25519*`).
- **Output**: `AskResult` JSON object (`content` is `null` when `output_path` is provided).

## 3. `nim_tdd_green` / `nim_worker.py tdd-green`

- **Inputs**:
  - `task_spec` (`str`, required): Concise specification of expected behavior.
  - `test_files` (`list[str]`, required): Paths inside `repo_root` containing failing tests.
  - `target_file` (`str`, required): Path inside `repo_root` to implement/update.
  - `test_command` (`str`, required): Whitelisted test command (e.g. `"pytest -q tests/unit/test_foo.py"`).
  - `repo_root` (`str`, required): Repository root path.
  - `model` (optional `str`): Overrides `NIM_MODEL` / `config.json`.
  - `reasoning_effort` (optional `str`): Optional thinking/reasoning parameter.
- **Pre-flight Validation**:
  1. `model` must be resolved.
  2. `test_files` and `target_file` confined to `repo_root` and checked against sensitive file patterns.
  3. `test_command` parsed with `shlex.split` (no shell metacharacters `;`, `&&`, `||`, `|`, `` ` ``, `$(`), executable in whitelist (`pytest`, `python -m pytest`, `npm test`, `cargo test`, `go test`), no dangerous override/eval flags (`-c`, `-e`, `-o`, `--eval`), path arguments confined to `repo_root`.
- **Execution Loop**:
  - Up to 3 iterations: generate -> strip single markdown code fence -> write `target_file` -> run `test_command` (`shell=False`, `timeout=120s`).
  - On test failure, feed only the tail of test output back to NIM for the next iteration.
- **Output**: `TddGreenResult` JSON object.
