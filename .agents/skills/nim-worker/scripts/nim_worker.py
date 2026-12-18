#!/usr/bin/env python3
"""AGY Skill CLI wrapper delegating to nim_worker.core with identical JSON contracts."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

# Avoid shadowing the nim_worker package with this script's own filename.
_SCRIPT_DIR = str(Path(__file__).resolve().parent)
sys.path = [p for p in sys.path if p != _SCRIPT_DIR]

# Allow running directly without editable install if PYTHONPATH is unset.
_REPO_SRC = Path(__file__).resolve().parents[4] / "src"
if _REPO_SRC.exists() and str(_REPO_SRC) not in sys.path:
    sys.path.insert(0, str(_REPO_SRC))

from nim_worker.core import run_ask, run_status, run_tdd_green  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="nim_worker", description="Standalone NVIDIA NIM Worker CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_status = sub.add_parser("status", help="Check endpoint, credentials, and available models")
    p_status.add_argument("--model", default=None)

    p_ask = sub.add_parser("ask", help="Run file-based prompt against NIM")
    p_ask.add_argument("--prompt", required=True)
    p_ask.add_argument("--repo-root", required=True)
    p_ask.add_argument("--context-file", action="append", dest="context_files", default=[])
    p_ask.add_argument("--output-path", default=None)
    p_ask.add_argument("--model", default=None)
    p_ask.add_argument("--reasoning-effort", default=None)

    p_tdd = sub.add_parser("tdd-green", help="Run autonomous TDD Green loop")
    p_tdd.add_argument("--task-spec", required=True)
    p_tdd.add_argument("--test-file", action="append", dest="test_files", required=True)
    p_tdd.add_argument("--target-file", required=True)
    p_tdd.add_argument("--test-command", required=True)
    p_tdd.add_argument("--repo-root", required=True)
    p_tdd.add_argument("--context-file", action="append", dest="context_files", default=[])
    p_tdd.add_argument("--max-tokens", type=int, default=4096)
    p_tdd.add_argument("--model", default=None)
    p_tdd.add_argument("--reasoning-effort", default=None)

    args = parser.parse_args(argv)
    if args.command == "status":
        result = run_status(model=args.model, interface="skill")
    elif args.command == "ask":
        result = run_ask(
            prompt=args.prompt,
            repo_root=args.repo_root,
            context_files=args.context_files,
            output_path=args.output_path,
            model=args.model,
            reasoning_effort=args.reasoning_effort,
            interface="skill",
        )
    elif args.command == "tdd-green":
        result = run_tdd_green(
            task_spec=args.task_spec,
            test_files=args.test_files,
            target_file=args.target_file,
            test_command=args.test_command,
            repo_root=args.repo_root,
            context_files=args.context_files,
            max_tokens=args.max_tokens,
            model=args.model,
            reasoning_effort=args.reasoning_effort,
            interface="skill",
        )
    else:  # pragma: no cover
        parser.error(f"Unknown command: {args.command}")
        return 2

    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
