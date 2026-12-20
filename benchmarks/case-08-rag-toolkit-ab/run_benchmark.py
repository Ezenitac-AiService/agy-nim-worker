#!/usr/bin/env python3
"""Fair 3-arm A/B benchmark harness for case-08-rag-toolkit-ab.

Defaults to --dry-run (zero network/API calls). Use --execute ONLY after
explicit user approval.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Any

FIXTURE_DIR = Path(__file__).resolve().parent
MODULES = ["chunker.py", "bm25_index.py", "log_sanitizer.py", "eval_metrics.py"]
MODEL = "gemini-helium-medium"


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _snapshot_tests_dir(tests_dir: Path) -> dict[str, str]:
    snapshot: dict[str, str] = {}
    for path in sorted(tests_dir.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts:
            snapshot[path.relative_to(tests_dir).as_posix()] = _sha256_file(path)
    return snapshot


def _weighted_costs(usage: dict[str, Any]) -> dict[str, float]:
    inp = float(usage.get("input_tokens") or 0)
    cache = float(usage.get("cache_read_tokens") or 0)
    out = float(usage.get("output_tokens") or 0)
    return {
        "w_1_02_4": round(inp + 0.2 * cache + 4.0 * out, 2),
        "w_1_01_5": round(inp + 0.1 * cache + 5.0 * out, 2),
        "w_gemini4_1_005_5": round(inp + 0.05 * cache + 5.0 * out, 2),
    }


def _ttl_status(wall_seconds: float) -> str:
    if wall_seconds <= 180.0:
        return "safe_le_180s"
    if wall_seconds <= 300.0:
        return "warn_181_300s"
    return "expired_gt_300s"


def _prepare_arm_workspace(dest: Path) -> dict[str, str]:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)
    shutil.copy2(FIXTURE_DIR / "BENCHMARK_SPEC.md", dest / "BENCHMARK_SPEC.md")
    shutil.copytree(FIXTURE_DIR / "tests", dest / "tests")
    for mod in MODULES:
        shutil.copy2(FIXTURE_DIR / "stubs" / mod, dest / mod)
    shutil.copy2(FIXTURE_DIR / "tasks_nim.json", dest / "tasks_nim.json")
    shutil.copy2(FIXTURE_DIR / "tasks_groq.json", dest / "tasks_groq.json")
    subprocess.run(["git", "init", "-q"], cwd=dest, check=True)
    return _snapshot_tests_dir(dest / "tests")


def _build_arm_plans() -> list[dict[str, Any]]:
    return [
        {
            "arm": "arm_a_solo",
            "model": MODEL,
            "worker_profile": None,
            "batch_mode": "solo",
            "prompt": (
                "Implement chunker.py, bm25_index.py, log_sanitizer.py, and eval_metrics.py "
                "directly (do NOT call any nim-worker MCP tools) to satisfy BENCHMARK_SPEC.md "
                "and pass all 4 tests in tests/. Do NOT modify tests/. Finish by printing PASS "
                "only after verifying pytest."
            ),
        },
        {
            "arm": "arm_b_nim",
            "model": MODEL,
            "worker_profile": "nim",
            "batch_mode": "single_4",
            "prompt": (
                "Use nim_tdd_batch ONCE with profile='nim', batch_timeout_seconds=180.0, "
                "and the 4 tasks in tasks_nim.json (repo_root=current directory). "
                "Do NOT call read_file on passing generated modules; accept via the <=1KB "
                "quality_gate summary. Do NOT modify tests/. Print PASS when done."
            ),
        },
        {
            "arm": "arm_b_groq",
            "model": MODEL,
            "worker_profile": "groq",
            "batch_mode": "single_4",
            "prompt": (
                "Use nim_tdd_batch ONCE with profile='groq', batch_timeout_seconds=180.0, "
                "and the 4 tasks in tasks_groq.json (repo_root=current directory). "
                "Do NOT call read_file on passing generated modules; accept via the <=1KB "
                "quality_gate summary. Do NOT modify tests/. If Groq hits HTTP 413/429 or "
                "times out, report the exact error clearly. Print PASS when all pass."
            ),
        },
    ]


def _load_groq_key_if_present() -> str | None:
    key_path = Path.home() / ".config" / "nim-worker" / "groq_api_key"
    if not key_path.exists():
        return None
    mode = key_path.stat().st_mode & 0o777
    if mode & 0o077:
        raise PermissionError(f"groq_api_key permissions too open ({oct(mode)}); expected 0600")
    return key_path.read_text(encoding="utf-8").strip() or None


def _run_independent_grade(ws: Path, baseline_tests: dict[str, str]) -> dict[str, Any]:
    after_tests = _snapshot_tests_dir(ws / "tests")
    hashes_unchanged = after_tests == baseline_tests
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ws)
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytest",
            "-q",
            "-c",
            "/dev/null",
            "-p",
            "no:cacheprovider",
            "tests",
        ],
        cwd=ws,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    summary_line = (proc.stdout.strip().splitlines() or [""])[-1]
    skipped_ok = "skipped" not in summary_line.lower()
    return {
        "pytest_passed": proc.returncode == 0 and hashes_unchanged and skipped_ok,
        "hashes_unchanged": hashes_unchanged,
        "pytest_summary": summary_line,
        "pytest_returncode": proc.returncode,
    }


def _line_counts(ws: Path) -> dict[str, int]:
    counts: dict[str, int] = {}
    for mod in MODULES:
        p = ws / mod
        counts[mod] = len(p.read_text(encoding="utf-8", errors="replace").splitlines()) if p.exists() else 0
    return counts


def _usage_log_path() -> Path:
    return Path.home() / ".local" / "state" / "nim-worker" / "usage.jsonl"


def _read_usage_lines(path: Path) -> list[str]:
    try:
        if not path.exists():
            return []
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def _summarize_worker_usage(lines: list[str]) -> dict[str, int]:
    calls = 0
    retries = 0
    prompt_tokens = 0
    completion_tokens = 0
    duration_ms = 0
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(rec, dict):
            continue
        calls += 1
        retries += int(rec.get("retries") or 0)
        prompt_tokens += int(rec.get("prompt_tokens") or 0)
        completion_tokens += int(rec.get("completion_tokens") or 0)
        duration_ms += int(rec.get("duration_ms") or 0)
    return {
        "calls": calls,
        "retries": retries,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "duration_ms": duration_ms,
    }


def _sanitize_response_tail(raw: Any, limit: int = 500) -> str:
    text = str(raw or "").strip()
    if len(text) > limit:
        text = text[-limit:]
    return text.replace(str(Path.home()), "~")


def _execute_arm(plan: dict[str, Any], work_root: Path, timeout_sec: int) -> dict[str, Any]:
    ws = work_root / plan["arm"]
    baseline_tests = _prepare_arm_workspace(ws)
    usage_path = _usage_log_path()
    before_usage_count = len(_read_usage_lines(usage_path))
    env = os.environ.copy()
    if plan["worker_profile"] == "groq":
        groq_key = _load_groq_key_if_present()
        if groq_key:
            env["GROQ_API_KEY"] = groq_key

    cmd = [
        "agy",
        "--model",
        plan["model"],
        "--output-format",
        "json",
        "--dangerously-skip-permissions",
        "--print-timeout",
        f"{timeout_sec}s",
        f"--print={plan['prompt']}",
    ]
    t0 = time.monotonic()
    proc = subprocess.run(cmd, cwd=ws, env=env, capture_output=True, text=True, timeout=timeout_sec + 30)
    wall = round(time.monotonic() - t0, 2)
    after_usage_lines = _read_usage_lines(usage_path)
    worker_usage = _summarize_worker_usage(after_usage_lines[before_usage_count:])

    agy_json: dict[str, Any] = {}
    try:
        agy_json = json.loads(proc.stdout)
    except json.JSONDecodeError:
        agy_json = {"parse_error": True, "stdout_tail": proc.stdout[-500:]}

    usage = agy_json.get("usage") if isinstance(agy_json, dict) else {}
    grade = _run_independent_grade(ws, baseline_tests)
    lines_by_file = _line_counts(ws)
    return {
        "arm": plan["arm"],
        "model": plan["model"],
        "worker_profile": plan["worker_profile"],
        "batch_mode": plan["batch_mode"],
        "returncode": proc.returncode,
        "wall_seconds": wall,
        "inner_duration_seconds": agy_json.get("duration_seconds"),
        "ttl_status": _ttl_status(wall),
        "lines_by_file": lines_by_file,
        "generated_total_lines": sum(lines_by_file.values()),
        "tokens": usage or {},
        "weighted_cost": _weighted_costs(usage or {}),
        "worker_usage": worker_usage,
        "response_tail": _sanitize_response_tail(agy_json.get("response")),
        **grade,
        "stderr_tail": proc.stderr[-400:] if proc.stderr else "",
        "env_note": (
            "If arm_b_groq MCP did not inherit GROQ_API_KEY, run nim_worker.py tdd-batch --profile groq."
            if plan["worker_profile"] == "groq" and not grade["pytest_passed"]
            else None
        ),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="case-08-rag-toolkit-ab runner")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Print plan without network calls (default)")
    mode.add_argument("--execute", action="store_true", help="Execute live 3-arm benchmark (approval required)")
    parser.add_argument("--work-dir", type=Path, default=None, help="Isolated temp workspace root")
    parser.add_argument("--out", type=Path, default=None, help="Path to write JSON results")
    parser.add_argument("--print-timeout", type=int, default=360, help="agy --print-timeout seconds")
    args = parser.parse_args(argv)

    plans = _build_arm_plans()
    if not args.execute:
        tests_snap = _snapshot_tests_dir(FIXTURE_DIR / "tests")
        payload = {
            "mode": "dry-run",
            "network_calls": 0,
            "modules": MODULES,
            "tests_sha256": tests_snap,
            "arms": [
                {
                    "arm": p["arm"],
                    "model": p["model"],
                    "worker_profile": p["worker_profile"],
                    "batch_mode": p["batch_mode"],
                }
                for p in plans
            ],
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    work_root = args.work_dir or Path(tempfile.mkdtemp(prefix="case08-rag-ab-"))
    work_root.mkdir(parents=True, exist_ok=True)
    results = [_execute_arm(p, work_root, args.print_timeout) for p in plans]
    output = json.dumps(results, indent=2, ensure_ascii=False)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output + "\n", encoding="utf-8")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
