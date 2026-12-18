#!/usr/bin/env python3
"""Deterministic AST-based static code quality judge (5 checks x 20 pts = 100)."""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path
from typing import Any


def _has_dangerous_calls(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in {"eval", "exec"}:
                return True
            for kw in node.keywords:
                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                    return True
    return False


def evaluate_python_file(path: Path) -> dict[str, Any]:
    """Evaluate a Python file across 5 deterministic quality checks (20 points each)."""
    text = path.read_text(encoding="utf-8", errors="replace")
    notes: list[str] = []

    no_markdown_fence = "```" not in text
    if not no_markdown_fence:
        notes.append("Contains leftover markdown code fence")

    try:
        tree = ast.parse(text)
        syntax_ok = True
    except SyntaxError as exc:
        syntax_ok = False
        notes.append(f"SyntaxError: {exc}")
        tree = None

    has_type_hints = False
    has_docstrings = False
    no_dangerous_calls = True

    if tree is not None:
        funcs = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
        public_funcs = [f for f in funcs if not f.name.startswith("_")]
        target_funcs = public_funcs or funcs
        if target_funcs:
            has_type_hints = all(
                (f.returns is not None) or any(a.annotation is not None for a in f.args.args)
                for f in target_funcs
            )
            has_docstrings = all(ast.get_docstring(f) is not None for f in target_funcs)
        else:
            has_type_hints = True
            has_docstrings = ast.get_docstring(tree) is not None

        if not has_type_hints:
            notes.append("Missing type annotations on public functions")
        if not has_docstrings:
            notes.append("Missing docstrings on public functions")

        no_dangerous_calls = not _has_dangerous_calls(tree)
        if not no_dangerous_calls:
            notes.append("Contains dangerous call (eval/exec/shell=True)")
    else:
        no_dangerous_calls = False

    checks = (syntax_ok, has_type_hints, has_docstrings, no_markdown_fence, no_dangerous_calls)
    score = sum(20 for ok in checks if ok)

    return {
        "syntax_ok": syntax_ok,
        "has_type_hints": has_type_hints,
        "has_docstrings": has_docstrings,
        "no_markdown_fence": no_markdown_fence,
        "no_dangerous_calls": no_dangerous_calls,
        "score": score,
        "notes": notes,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Static Python code quality judge")
    parser.add_argument("file", type=Path)
    args = parser.parse_args(argv)
    print(json.dumps(evaluate_python_file(args.file), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
