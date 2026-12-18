# Research & Design Decisions: 008-classroom-lab-guide

**Feature**: `008-classroom-lab-guide` | **Date**: 2026-12-18

## 1. Document Separation (`FR-001`)

- **Decision**: Keep `docs/CLASSROOM_QUICKSTART.md` completely untouched as a 5-minute quick reference card, and create `docs/CLASSROOM_LAB_GUIDE.md` as the comprehensive, step-by-step hands-on curriculum guide. Link it prominently in `README.md`.
- **Rationale**: Trainees who already know the workflow can use the 1-page quickstart, while first-time trainees get full explanations, prompts, expected outputs, and troubleshooting.

## 2. Demystifying `/speckit-implement` Worker Invocation (`FR-003`, `FR-004`)

- **Decision**: Dedicate a visual Mermaid sequence diagram + explicit comparison table explaining:
  1. **Automatic MCP Delegation**: When `init-project.sh` initializes the project, it installs `GEMINI.md` (routing & zero-re-read rules) and `.agents/skills/nim-worker/`. Running `/speckit-implement` makes `agy` read `tasks.md` and `GEMINI.md` -> `agy` writes `[TEST]` (Red) itself -> for `[IMPL]` tasks matching `150+` lines / `nim_tdd_batch` / `>=10KB` context, `agy` automatically invokes `nim_tdd_batch` / `nim_tdd_green` via MCP without the trainee typing CLI commands.
  2. **Why Some Tasks Stay Frontier-Only**: Small tasks (`<150` lines), config edits, and debugging are intentionally executed directly by `agy` (normal behavior per `GEMINI.md` & Constitution IX).
  3. **Manual Skill CLI Fallback**: Exact `tdd-batch --tasks-file tasks.json --profile <name>` command if MCP is unregistered or when testing a specific backend (`nim` / `groq` / `team_gpu`).
  4. **Verification**: How trainees confirm worker execution (`quality_gate` summary, `total_worker_tokens`, `usage.jsonl` inspection without secrets).

## 3. Two-Part Walkthrough Structure (`FR-002`)

- **Part 1 (End-to-End Mini Project)**: A concrete 2-module Python mini-project ("Order & Discount Engine" — `config_tax.py` small `<50` lines handled by Frontier solo + `order_workflow.py` & `billing_report.py` `150+` lines delegated to `nim_tdd_batch`), including exact `/speckit-specify`, `/speckit-clarify`, `/speckit-plan`, `/speckit-tasks`, `/speckit-analyze`, `/speckit-implement`, `/speckit-converge` prompts, expected `tasks.md`, sample `tasks.json`, and test snippets.
- **Part 2 (Reusable Generic Templates)**: Fill-in-the-blank `/speckit-*` prompt templates for trainees' own ML/DL/LLM/RAG projects.
- **Part 3 (Profile Switch & Troubleshooting)**: `nim`/`groq` → `team_gpu` (`private_lan`, `reasoning_effort="none"`) transition + 6 common lab troubleshooting cases.
