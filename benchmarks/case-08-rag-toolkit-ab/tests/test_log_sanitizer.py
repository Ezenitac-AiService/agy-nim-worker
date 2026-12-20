"""Frozen tests for log_sanitizer.py."""

from __future__ import annotations

import json

from log_sanitizer import SanitizeReport, sanitize_record, sanitize_text, summarize_jsonl_lines


def test_sanitize_text_masks_all_categories() -> None:
    fake_sk = "sk" + "-test1234567890abcdef"
    fake_jwt = "eyJhbGciOiJIUzI1NiJ9" + ".eyJzdWIiOiIxMjMifQ" + ".signatureValue1234"
    fake_db = "postgres" + "://admin:secretpass@db.internal:5432/app"
    sample = (
        f"key={fake_sk} jwt={fake_jwt} db={fake_db} "
        "mail=user.name@example.com ip=10.20.30.40 local=127.0.0.1 phone=010-1234-5678"
    )
    report = sanitize_text(sample, preserve_loopback=True)
    assert isinstance(report, SanitizeReport)
    assert fake_sk not in report.text
    assert fake_jwt not in report.text
    assert "secretpass" not in report.text
    assert "user.name@example.com" not in report.text
    assert "10.20.30.40" not in report.text
    assert "127.0.0.1" in report.text
    assert "010-1234-5678" not in report.text
    assert "[REDACTED:API_KEY]" in report.text
    assert "[REDACTED:JWT]" in report.text
    assert "[REDACTED:DB_URI]" in report.text
    assert "[REDACTED:EMAIL]" in report.text
    assert "[REDACTED:IPV4]" in report.text
    assert "[REDACTED:PHONE]" in report.text
    assert report.total_redactions == sum(report.replacements.values()) >= 6


def test_sanitize_record_recursive_and_non_mutating() -> None:
    original = {
        "level": "INFO",
        "password": "my-secret-value",
        "nested": [{"msg": "contact ops@example.org from 10.0.0.5"}],
        "tags": ("ok", "010-9876-5432"),
    }
    cleaned, counts = sanitize_record(original)
    assert original["password"] == "my-secret-value"
    assert cleaned["password"] == "[REDACTED:SECRET_KEY]"
    assert "ops@example.org" not in cleaned["nested"][0]["msg"]
    assert "10.0.0.5" not in cleaned["nested"][0]["msg"]
    assert "010-9876-5432" not in cleaned["tags"][1]
    assert sum(counts.values()) >= 4


def test_summarize_jsonl_lines_handles_bad_lines() -> None:
    lines = [
        json.dumps({"level": "INFO", "msg": "user=a@b.com"}),
        "{bad json",
        json.dumps({"level": "ERROR", "msg": "ip=10.1.2.3", "token": "abc"}),
        "",
    ]
    summary = summarize_jsonl_lines(lines)
    assert summary["total_lines"] == 4
    assert summary["valid_records"] == 2
    assert summary["parse_errors"] == 1
    assert summary["level_counts"] == {"INFO": 1, "ERROR": 1}
    assert summary["total_redactions"] >= 3
    assert len(summary["sanitized_records"]) == 2
