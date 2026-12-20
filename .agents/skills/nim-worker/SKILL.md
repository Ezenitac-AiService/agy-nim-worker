---
name: nim-worker
description: >-
  Delegate batch or large-file (150+ lines) TDD Green implementation to the
  standalone OpenAI-compatible worker (NVIDIA NIM, Groq, local/LAN GPU) via
  scripts/nim_worker.py when MCP tools are unavailable or CLI is preferred.
---

# Standalone TDD Worker Skill

## Rules
1. **Secret Hygiene**: Never read, print, or transmit `NVIDIA_API_KEY`, `GROQ_API_KEY`, or `~/.config/nim-worker/api_key`.
2. **Delegation Threshold**: Delegate only `>=150` line implementations, multi-task GREEN batches (`tdd-batch`, 2–4 tasks, `180s` timeout), or `>=10KB` context tasks. Handle small edits and complex debugging directly.
3. **Zero Re-Read**: When `passed=true`, trust the `<=1KB` `quality_gate` summary (`diff_stat`, `public_symbols`, `warning_count`); do NOT `read_file` passing generated files.
4. **Profile Switching**: Use `--profile nim` (classroom), `--profile groq` (fast, 8k TPM cap), or `--profile local` / `--profile team_gpu` (worker-only local/LAN traffic; frontier/tests/specs separate).

## Commands
- `python3 .agents/skills/nim-worker/scripts/nim_worker.py status [--profile <name>]` (first setup or troubleshooting only)
- `python3 .agents/skills/nim-worker/scripts/nim_worker.py tdd-batch --tasks-file <tasks.json> --repo-root <root> [--batch-timeout 180] [--fail-fast] [--profile <name>]`
- `python3 .agents/skills/nim-worker/scripts/nim_worker.py tdd-green --task-spec "<spec>" --test-file <rel_test> --target-file <rel_target> --test-command "pytest -q <rel_test>" --repo-root <root> [--profile <name>]`
- `python3 .agents/skills/nim-worker/scripts/nim_worker.py ask --prompt "<prompt>" --repo-root <root> --context-file <rel_path> --output-path <rel_out> [--profile <name>]`
