---
name: nim-worker
description: >-
  Delegate TDD Green implementation or file-based boilerplate generation to the
  standalone NVIDIA NIM remote worker via scripts/nim_worker.py when MCP tools
  are unavailable or CLI invocation is preferred.
---

# NVIDIA NIM Remote Worker Skill

## Non-Negotiable Rules

1. **Never read or expose secrets directly**: Do NOT read, print, `cat`, or transmit `NVIDIA_API_KEY` or `~/.config/nim-worker/api_key` using shell commands or `curl`.
2. **Always invoke via wrapper script**: Call `./scripts/nim_worker.py` (`status`, `ask`, `tdd-green`) using the project's `.venv/bin/python` (or `python3`).
3. **Keep frontier context minimal**: Only read the JSON summary returned by `nim_worker.py` and `git diff` / `diff_stat`. Do NOT load entire generated files into context unless reviewing a failure.
4. **Never bypass blocks or limits**: If a call fails due to sensitive-file blocking, `repo_root` confinement, HTTP 429 rate limits, or network errors, stop and report the exact JSON summary to the user without attempting workarounds.

## Commands

- **Status check**:
  `python3 .agents/skills/nim-worker/scripts/nim_worker.py status`
- **File-based ask**:
  `python3 .agents/skills/nim-worker/scripts/nim_worker.py ask --prompt "<prompt>" --repo-root <repo_root> --context-file <rel_path> --output-path <rel_out>`
- **TDD Green loop**:
  `python3 .agents/skills/nim-worker/scripts/nim_worker.py tdd-green --task-spec "<spec>" --test-file <rel_test> --target-file <rel_target> --test-command "pytest -q <rel_test>" --repo-root <repo_root>`

## Global Installation (Optional)

To reuse across repositories in Antigravity (`agy`), copy this directory to `~/.gemini/config/skills/nim-worker/`.
