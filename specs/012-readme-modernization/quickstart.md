# Quickstart Validation Guide: `012-readme-modernization`

1. Run TDD Red/Green docs test:
   ```bash
   .venv/bin/pytest -q tests/unit/test_release_docs.py tests/unit/test_case08_fixture.py
   ```
2. Verify zero leaks / forbidden privacy claims:
   ```bash
   grep -rnE "/Users/dev/|nvapi-|gsk_|192\.168\.0\.175|완전 사내|완전 로컬|zero[[:space:]-]+cloud[[:space:]-]+leakage|코드[[:space:]]*외부[[:space:]]*비노출" README.md docs/ || echo "ZERO_ISSUES"
   ```
3. Commit & push to `origin/main` and confirm clean tree.
