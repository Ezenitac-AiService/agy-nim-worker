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
HYGIENE_SCOPE_FILES = [
    REPO_ROOT / "docs" / "BOARD_AB_AND_PRIVACY_REALITY.md",
    REPO_ROOT / "README.md",
    REPO_ROOT / "docs" / "FINAL_PROJECT_REPORT.md",
    REPO_ROOT / "docs" / "CLASSROOM_LAB_GUIDE.md",
    REPO_ROOT / "docs" / "CLASSROOM_QUICKSTART.md",
    REPO_ROOT / "specs" / "007-worker-token-efficiency" / "efficiency-benchmark-report.md",
    REPO_ROOT / "templates" / "GEMINI.md.template",
    REPO_ROOT / ".agents" / "skills" / "nim-worker" / "SKILL.md",
]
FORBIDDEN_LITERALS = [
    "완전 사내",
    "완전 로컬",
    "클라우드 전송 0바이트로 동일",
]
FORBIDDEN_REGEXES = [
    re.compile(r"zero[\s-]+cloud[\s-]+leakage", re.IGNORECASE),
    re.compile(r"(클라우드|외부)\s*(코드\s*)?전송\s*\*{0,2}0바이트\*{0,2}"),
    re.compile(r"코드\s*외부\s*비노출"),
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


def test_board_ab_and_privacy_reality_ssot_complete() -> None:
    ssot = REPO_ROOT / "docs" / "BOARD_AB_AND_PRIVACY_REALITY.md"
    assert ssot.exists(), f"Missing canonical SSOT doc: {ssot}"
    text = ssot.read_text(encoding="utf-8")
    for token in [
        "case-06-batch-ab",
        "case-07-board-ab",
        "-31.68%",
        "40.72",
        "403.74",
        "25,671",
        "60,911",
        "505",
        "963",
        "+24.10%",
        "+13.59%",
        "+13.04%",
        "0.05",
        "2027-01-12",
        "1.25",
        "n=1",
        "nim_ask",
        "아니요",
        "read_file",
        "프롬프트",
        "ASI03",
        "ASI06",
        "ZDR",
        "에어갭",
        "VPC",
    ]:
        assert token in text, f"BOARD_AB_AND_PRIVACY_REALITY.md missing: {token}"


def test_hygiene_scope_no_forbidden_privacy_phrases_or_leaks() -> None:
    link_re = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
    violations: list[str] = []
    for path in HYGIENE_SCOPE_FILES:
        assert path.exists(), f"Missing scoped file: {path}"
        text = path.read_text(encoding="utf-8")
        for needle in ("/Users/dev/", "nvapi-", "gsk_", "192.168.0.175"):
            if needle in text:
                violations.append(f"{path.name}: leaked {needle!r}")
        for lit in FORBIDDEN_LITERALS:
            if lit in text:
                violations.append(f"{path.name}: forbidden literal {lit!r}")
        for rx in FORBIDDEN_REGEXES:
            match = rx.search(text)
            if match:
                violations.append(f"{path.name}: forbidden pattern {match.group(0)!r}")
        if path.suffix == ".md":
            for target in link_re.findall(text):
                if target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                clean_target = target.split("#", 1)[0]
                if not clean_target:
                    continue
                resolved = (path.parent / clean_target).resolve()
                if not resolved.exists():
                    violations.append(f"{path.name}: broken relative link {target!r}")
    assert not violations, "Hygiene/link violations:\n" + "\n".join(violations)


def test_classroom_lab_guide_delegation_checklist_and_links() -> None:
    guide = (REPO_ROOT / "docs" / "CLASSROOM_LAB_GUIDE.md").read_text(encoding="utf-8")
    for token in [
        "BOARD_AB_AND_PRIVACY_REALITY.md",
        "case-07-board-ab",
        "case-06-batch-ab",
        "Frontier Solo",
        "nim_tdd_batch",
        "Air-gapped",
        "413",
        "429",
        "180",
    ]:
        assert token in guide, f"CLASSROOM_LAB_GUIDE.md missing checklist/case token: {token}"


def test_readme_links_board_ab_ssot_and_shows_contrast() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    for token in [
        "docs/BOARD_AB_AND_PRIVACY_REALITY.md",
        "case-06-batch-ab",
        "case-07-board-ab",
        "-31.68%",
        "+13.59%",
        "+24.10%",
    ]:
        assert token in readme, f"README.md missing contrast/link token: {token}"


ALL_MARKDOWN_DOCS = [REPO_ROOT / "README.md"] + sorted((REPO_ROOT / "docs").glob("*.md"))
EXPECTED_README_HEADINGS = [
    "## 목차",
    "## 1. 배경 및 핵심 실측 결론",
    "## 2. 보안 및 프라이버시 경계",
    "## 3. 설치",
    "## 4. 사용법",
    "## 5. 역할 분담 및 디렉터리 구조",
    "## 6. 모델 및 백엔드 벤치마크",
    "## 7. 상세 문서",
    "## 8. 라이선스",
]
GFM_CLOSING_BUG_RE = re.compile(r"[^\s*][)\]`”’\"']\*\*[가-힣A-Za-z0-9]")


def _gh_slug(heading: str) -> str:
    s = heading.lstrip("#").strip().lower()
    s = re.sub(r"[^\w\s-]", "", s)
    return re.sub(r"\s+", "-", s)


def test_readme_badges_order_toc_and_details() -> None:
    readme = (REPO_ROOT / "README.md").read_text(encoding="utf-8")
    assert "actions/workflows/" not in readme, "Must not use fake GitHub Actions CI badge"
    badge_links = re.findall(r"\[!\[[^\]]+\]\(([^)]+)\)\]\(([^)]+)\)", readme)
    assert 1 <= len(badge_links) <= 5, f"Expected 1..5 clickable badges, got {len(badge_links)}"
    for img_url, _target in badge_links:
        assert "style=flat" in img_url, f"Badge missing style=flat: {img_url}"
    assert "pytest" in readme and "offline" in readme.lower()
    assert "<details>" in readme and "</details>" in readme

    headings = [line.strip() for line in readme.splitlines() if line.startswith("## ")]
    assert headings == EXPECTED_README_HEADINGS, f"Unexpected section order: {headings}"

    valid_slugs = {_gh_slug(h) for h in headings}
    toc_links = re.findall(r"\[[^\]]+\]\((#[^)]+)\)", readme)
    assert toc_links, "README.md missing TOC anchor links"
    for anchor in toc_links:
        assert anchor[1:] in valid_slugs, f"Broken TOC anchor: {anchor!r}"


def test_all_docs_no_gfm_korean_bold_bugs() -> None:
    hits: list[str] = []
    for path in ALL_MARKDOWN_DOCS:
        in_code = False
        for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                continue
            for m in GFM_CLOSING_BUG_RE.findall(line):
                hits.append(f"{path.name}:L{idx} -> {m!r}")
    assert not hits, "GFM Korean bold delimiter bugs:\n" + "\n".join(hits)


def test_all_docs_block_spacing_md022_md031() -> None:
    issues: list[str] = []
    for path in ALL_MARKDOWN_DOCS:
        lines = path.read_text(encoding="utf-8").splitlines()
        in_code = False
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith("```"):
                if not in_code and i > 0:
                    prev = lines[i - 1].strip()
                    if prev != "" and not prev.startswith(">"):
                        issues.append(f"{path.name}:L{i+1} MD031 missing blank line before fence")
                if in_code and i + 1 < len(lines):
                    nxt = lines[i + 1].strip()
                    if nxt != "" and not nxt.startswith(">"):
                        issues.append(f"{path.name}:L{i+1} MD031 missing blank line after fence")
                in_code = not in_code
                continue
            if in_code:
                continue
            if line.startswith("#") and i + 1 < len(lines) and lines[i + 1].strip() != "":
                issues.append(f"{path.name}:L{i+1} MD022 missing blank line after heading")
    assert not issues, "Markdown spacing issues:\n" + "\n".join(issues)
