"""Unit tests verifying public GitHub release documentation, links, license, and hygiene (TDD Red)."""

from __future__ import annotations

from pathlib import Path
import re

REPO_ROOT = Path(__file__).resolve().parents[2]
RELEASE_DOCS = [
    REPO_ROOT / "README.md",
    REPO_ROOT / "LICENSE",
    REPO_ROOT / "docs" / "PROJECT_OVERVIEW.md",
    REPO_ROOT / "docs" / "VERIFICATION_AND_AUDIT.md",
    REPO_ROOT / "docs" / "CLASSROOM_LAB_GUIDE.md",
]


def test_required_release_documents_exist() -> None:
    for doc in RELEASE_DOCS:
        assert doc.exists(), f"Missing release document: {doc}"
        assert len(doc.read_text(encoding="utf-8").strip()) > 0


def test_license_contains_mit_and_educational_as_is_disclaimer() -> None:
    text = (REPO_ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in text
    assert "Ezenitac-AiService" in text
    assert "AS IS" in text
    assert "교육" in text or "educational" in text.lower()
    assert "유지보수" in text or "maintenance" in text.lower()


def test_readme_contains_required_sections_and_matches_pyproject() -> None:
    pyproject = (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'readme = "README.md"' in pyproject

    text = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    for token in [
        "docs/PROJECT_OVERVIEW.md",
        "docs/VERIFICATION_AND_AUDIT.md",
        "LICENSE",
        "qwen/qwen4-35b-a3b",
        "init-project.sh",
        "MIT",
    ]:
        assert token in text, f"README.md missing expected reference: {token}"


def test_relative_markdown_links_resolve_and_no_personal_paths_or_secrets() -> None:
    link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    for doc in RELEASE_DOCS:
        text = doc.read_text(encoding="utf-8")
        assert "/Users/dev/" not in text, f"Personal absolute path leaked in {doc}"
        assert "nvapi-" not in text, f"API key prefix leaked in {doc}"
        assert "gsk_" not in text, f"Groq API key prefix leaked in {doc}"
        assert "192.168.0.175" not in text, f"Internal LAN IP leaked in {doc}"

        if doc.suffix == ".md":
            for target in link_re.findall(text):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                clean_target = target.split("#", 1)[0]
                if not clean_target:
                    continue
                resolved = (doc.parent / clean_target).resolve()
                assert resolved.exists(), f"Broken relative link {target!r} in {doc}"


def test_classroom_lab_guide_covers_end_to_end_flow_and_is_linked() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "docs/CLASSROOM_LAB_GUIDE.md" in readme

    guide = (REPO_ROOT / "docs" / "CLASSROOM_LAB_GUIDE.md").read_text(encoding="utf-8")
    for required_token in [
        "init-project.sh",
        "uv venv",
        "pytest",
        "/speckit-specify",
        "/speckit-plan",
        "/speckit-tasks",
        "/speckit-implement",
        "/speckit-converge",
        "nim_tdd_batch",
        "tdd-batch",
        "tasks.json",
        "quality_gate",
        "usage.jsonl",
        "GROQ_API_KEY",
        "team_gpu",
        "reasoning_effort",
        "1부",
        "2부",
        "3부",
    ]:
        assert required_token in guide, f"CLASSROOM_LAB_GUIDE.md missing: {required_token}"
