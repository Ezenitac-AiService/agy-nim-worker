"""Unit tests for deterministic static code quality judge scripts/audit_quality.py (TDD Red)."""

from __future__ import annotations

from pathlib import Path
import sys

sys.path.insert(0, str(Path("/Users/dev/DEV/agy-nim-worker/scripts")))
from audit_quality import evaluate_python_file  # type: ignore[import-not-found]


def test_clean_typed_documented_code_scores_100(tmp_path: Path) -> None:
    p = tmp_path / "good.py"
    p.write_text(
        '"""Math helpers."""\n\n\ndef add(a: int, b: int) -> int:\n    """Return sum of a and b."""\n    return a + b\n',
        encoding="utf-8",
    )
    res = evaluate_python_file(p)
    assert res["syntax_ok"] is True
    assert res["has_type_hints"] is True
    assert res["has_docstrings"] is True
    assert res["no_markdown_fence"] is True
    assert res["no_dangerous_calls"] is True
    assert res["score"] == 100


def test_detects_missing_hints_docstrings_and_dangerous_calls(tmp_path: Path) -> None:
    p = tmp_path / "bad.py"
    p.write_text(
        "import subprocess\n\ndef run(cmd):\n    eval(cmd)\n    subprocess.run(cmd, shell=True)\n",
        encoding="utf-8",
    )
    res = evaluate_python_file(p)
    assert res["syntax_ok"] is True
    assert res["has_type_hints"] is False
    assert res["has_docstrings"] is False
    assert res["no_dangerous_calls"] is False
    assert res["score"] == 40


def test_detects_syntax_error_and_markdown_fence(tmp_path: Path) -> None:
    p = tmp_path / "broken.py"
    p.write_text("```python\ndef x(:\n    pass\n```\n", encoding="utf-8")
    res = evaluate_python_file(p)
    assert res["syntax_ok"] is False
    assert res["no_markdown_fence"] is False
    assert res["score"] < 100
