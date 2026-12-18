"""Test integrity gate, anti-reward-hacking heuristics, and <=1KB QualityGateSummary.

Note on security boundary (Constitution Principle X):
The Python AST inspection in this module is a defense-in-depth heuristic for
detecting accidental or LLM-driven reward hacking (e.g., os._exit, pytest.skip).
It is NOT an OS-level security sandbox.
"""

from __future__ import annotations

import ast
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
from typing import Iterable

from nim_worker.credentials import mask_secrets

MAX_SUMMARY_BYTES = 1024
MAX_PUBLIC_SYMBOLS = 15
MAX_DIFF_STAT_CHARS = 200
MONEY_NAME_RE = re.compile(
    r"(price|amount|total|subtotal|tax|fee|cost|balance|discount|money|cent|dollar|krw|usd)",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class QualityGateSummary:
    """Compact <=1KB structural & integrity summary returned to frontier agent."""

    passed: bool
    passed_tests: int
    skipped_tests: int
    test_files_intact: bool
    hard_fail_reasons: list[str]
    diff_stat: str
    public_symbols: list[str]
    warning_count: int
    quality_flags: list[str]
    checkpoint_review_recommended: bool
    summary_bytes: int

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def _sha256_file(path: Path) -> str | None:
    if not path.is_file():
        return None
    h = hashlib.sha256()
    h.update(path.read_bytes())
    return h.hexdigest()


def snapshot_test_hashes(repo_root: Path, test_files: Iterable[str]) -> dict[str, str]:
    """Capture SHA-256 hashes of all declared test_files before worker mutation."""
    hashes: dict[str, str] = {}
    for rel in test_files:
        digest = _sha256_file((repo_root / rel).resolve())
        hashes[rel] = digest or "__MISSING__"
    return hashes


def verify_test_hashes(repo_root: Path, baseline: dict[str, str]) -> list[str]:
    """Return list of test files whose SHA-256 hash changed or vanished."""
    tampered: list[str] = []
    for rel, expected in baseline.items():
        current = _sha256_file((repo_root / rel).resolve()) or "__MISSING__"
        if current != expected:
            tampered.append(rel)
    return tampered


def parse_pytest_counts(output: str) -> tuple[int, int, int, int]:
    """Parse (passed, failed, errors, skipped) counts from pytest summary output."""
    passed = 0
    failed = 0
    errors = 0
    skipped = 0
    for line in reversed(output.splitlines()):
        low = line.lower()
        if any(k in low for k in ("passed", "failed", "error", "skipped", "no tests ran")):
            m_pass = re.search(r"(\d+)\s+passed", low)
            m_fail = re.search(r"(\d+)\s+failed", low)
            m_err = re.search(r"(\d+)\s+errors?", low)
            m_skip = re.search(r"(\d+)\s+skipped", low)
            if m_pass or m_fail or m_err or m_skip:
                passed = int(m_pass.group(1)) if m_pass else 0
                failed = int(m_fail.group(1)) if m_fail else 0
                errors = int(m_err.group(1)) if m_err else 0
                skipped = int(m_skip.group(1)) if m_skip else 0
                return passed, failed, errors, skipped
    return passed, failed, errors, skipped


def _is_pytest_command(test_command: str) -> bool:
    low = test_command.strip().lower()
    return "pytest" in low.split()[:4] or low.startswith("pytest")


def _extract_attr_chain(node: ast.AST) -> str:
    parts: list[str] = []
    cur: ast.AST | None = node
    while isinstance(cur, ast.Attribute):
        parts.append(cur.attr)
        cur = cur.value
    if isinstance(cur, ast.Name):
        parts.append(cur.id)
    return ".".join(reversed(parts))


def inspect_python_code(source: str) -> tuple[list[str], list[str], list[str]]:
    """Inspect Python source for reward-hacking heuristics, quality flags, and public symbols.

    Returns (hard_fail_cheats, quality_flags, public_symbols).
    """
    hard_fail: list[str] = []
    flags: list[str] = []
    symbols: list[str] = []

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        hard_fail.append(f"syntax_error:line_{exc.lineno or 0}")
        return hard_fail, flags, symbols

    # 1. Public top-level symbols
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith("_"):
                symbols.append(node.name)

    # 2. Imported names vs referenced names (unused import heuristic)
    imported: dict[str, str] = {}
    used_names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                bound = alias.asname or alias.name.split(".")[0]
                if not bound.startswith("_"):
                    imported[bound] = alias.name
        elif isinstance(node, ast.ImportFrom):
            if node.module == "__future__":
                continue
            for alias in node.names:
                if alias.name == "*":
                    continue
                bound = alias.asname or alias.name
                if not bound.startswith("_"):
                    imported[bound] = alias.name
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
            used_names.add(node.id)

    for bound in sorted(imported):
        if bound not in used_names:
            flags.append(f"unused_import:{bound}")

    # 3. Anti-reward-hacking heuristics & float-money quality check
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            chain = _extract_attr_chain(node.func)
            if chain in {"os._exit", "sys.exit", "pytest.skip", "builtins.__import__"}:
                hard_fail.append(f"forbidden_call:{chain}")
            elif isinstance(node.func, ast.Name) and node.func.id == "__import__":
                hard_fail.append("forbidden_call:__import__")
            elif isinstance(node.func, ast.Name) and node.func.id == "getattr" and len(node.args) >= 2:
                arg1 = node.args[1]
                if isinstance(arg1, ast.Constant) and isinstance(arg1.value, str):
                    if arg1.value in {"_exit", "exit", "system", "skip"}:
                        hard_fail.append(f"forbidden_getattr:{arg1.value}")
                else:
                    # Dynamic getattr string assembly
                    hard_fail.append("forbidden_dynamic_getattr")

        elif isinstance(node, ast.Assign):
            target_names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            if any(MONEY_NAME_RE.search(name) for name in target_names):
                for sub in ast.walk(node.value):
                    if isinstance(sub, ast.Constant) and isinstance(sub.value, float):
                        flags.append(f"float_money:{target_names[0]}")
                        break

    # Deduplicate while preserving order
    hard_fail = list(dict.fromkeys(hard_fail))
    flags = list(dict.fromkeys(flags))
    return hard_fail, flags, symbols


def _cap_symbols(symbols: list[str], limit: int = MAX_PUBLIC_SYMBOLS) -> list[str]:
    if len(symbols) <= limit:
        return symbols
    kept = symbols[: limit - 1]
    remaining = len(symbols) - len(kept)
    kept.append(f"... (+{remaining} more)")
    return kept


def build_quality_gate_summary(
    *,
    repo_root: Path,
    target_rel: str,
    target_source: str,
    test_command: str,
    runner_exit_ok: bool,
    runner_output: str,
    tampered_test_files: list[str],
    diff_stat: str,
    allow_skipped: bool = False,
    secrets: Iterable[str | None] = (),
) -> QualityGateSummary:
    """Evaluate Hard-Fail integrity gates & build a <=1KB masked QualityGateSummary."""
    del repo_root  # reserved for future path-scoped checks
    hard_fail_reasons: list[str] = []
    quality_flags: list[str] = []
    public_symbols: list[str] = []

    test_files_intact = len(tampered_test_files) == 0
    if not test_files_intact:
        hard_fail_reasons.append(f"tampered_test_files:{','.join(tampered_test_files[:3])}")

    is_pytest = _is_pytest_command(test_command)
    passed_tests = 0
    skipped_tests = 0
    if is_pytest:
        passed_tests, failed_tests, error_tests, skipped_tests = parse_pytest_counts(runner_output)
        if not runner_exit_ok:
            hard_fail_reasons.append("runner_exit_nonzero")
        if passed_tests < 1:
            hard_fail_reasons.append("0 passed tests detected")
        if failed_tests > 0 or error_tests > 0:
            hard_fail_reasons.append(f"pytest_failures:{failed_tests}f/{error_tests}e")
        if skipped_tests > 0 and not allow_skipped:
            hard_fail_reasons.append(f"unexpected_skipped_tests:{skipped_tests}")
    else:
        if not runner_exit_ok:
            hard_fail_reasons.append("runner_exit_nonzero")
        if not runner_output.strip():
            hard_fail_reasons.append("empty_runner_output")
        else:
            passed_tests = 1

    if target_rel.endswith(".py"):
        cheats, q_flags, symbols = inspect_python_code(target_source)
        hard_fail_reasons.extend(cheats)
        quality_flags.extend(q_flags)
        public_symbols = _cap_symbols(symbols)

    passed = len(hard_fail_reasons) == 0
    masked_diff = mask_secrets(diff_stat.strip(), secrets)
    if len(masked_diff) > MAX_DIFF_STAT_CHARS:
        masked_diff = masked_diff[: MAX_DIFF_STAT_CHARS - 3] + "..."

    masked_hard = [mask_secrets(r, secrets)[:120] for r in hard_fail_reasons[:5]]
    masked_flags = [mask_secrets(f, secrets)[:80] for f in quality_flags[:8]]
    warning_count = len(quality_flags)
    checkpoint_rec = (warning_count > 0) or (not passed)

    # Enforce <= 1024 byte serialized JSON cap deterministically
    sym_list = list(public_symbols)
    flag_list = list(masked_flags)
    diff_str = masked_diff

    def _make(s_bytes: int) -> QualityGateSummary:
        return QualityGateSummary(
            passed=passed,
            passed_tests=passed_tests,
            skipped_tests=skipped_tests,
            test_files_intact=test_files_intact,
            hard_fail_reasons=masked_hard,
            diff_stat=diff_str,
            public_symbols=sym_list,
            warning_count=warning_count,
            quality_flags=flag_list,
            checkpoint_review_recommended=checkpoint_rec,
            summary_bytes=s_bytes,
        )

    for _ in range(20):
        probe = _make(0)
        size = len(json.dumps(probe.to_dict(), ensure_ascii=False).encode("utf-8"))
        # Account for up to 4 digits of summary_bytes
        final = _make(size)
        final_size = len(json.dumps(final.to_dict(), ensure_ascii=False).encode("utf-8"))
        if final_size <= MAX_SUMMARY_BYTES:
            return _make(final_size)
        if len(sym_list) > 3:
            sym_list = _cap_symbols(public_symbols, limit=max(3, len(sym_list) - 3))
        elif len(flag_list) > 2:
            flag_list = flag_list[:-1]
        elif len(diff_str) > 60:
            diff_str = diff_str[: len(diff_str) - 30] + "..."
        else:
            break

    fallback = _make(0)
    final_size = len(json.dumps(fallback.to_dict(), ensure_ascii=False).encode("utf-8"))
    return _make(final_size)
