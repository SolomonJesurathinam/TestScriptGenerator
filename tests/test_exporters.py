import json
from pathlib import Path
from backend.exporters import (
    parse_markdown_test_cases,
    export_to_gherkin,
    export_to_playwright_ts,
    export_to_csv,
    export_to_json,
    score_test_suite,
)

SAMPLE_MD = """# Checkout Flow

| Test Case ID | Title | Priority | Preconditions | Steps | Expected Result |
| --- | --- | --- | --- | --- | --- |
| TC-01 | Guest checkout with valid card | High | Cart has 1 item | 1. Open checkout<br>2. Enter card details | Order confirmation is displayed |
| TC-02 | Expired promo code rejected | Medium | Cart has 1 item | 1. Apply EXPIRED20 | Validation error shown |
| TC-03 | Unauthorized checkout blocked (PCI security check) | Critical | Session expired | 1. Submit payment without auth token | HTTP 401 unauthorized error shown |
"""


def test_parse_markdown_test_cases():
    rows = parse_markdown_test_cases(SAMPLE_MD)
    assert len(rows) == 3
    assert rows[0]["Test Case ID"] == "TC-01"
    assert rows[0]["Section"] == "Checkout Flow"
    assert "Enter card details" in rows[0]["Steps"]


def test_export_to_gherkin():
    feature = export_to_gherkin(SAMPLE_MD, feature_name="Guest Checkout")
    assert "Feature: Guest Checkout" in feature
    assert "@high" in feature
    assert "Scenario: [TC-01] Guest checkout with valid card" in feature
    assert "Given Cart has 1 item" in feature
    assert "When Open checkout" in feature
    assert "And Enter card details" in feature
    assert "Then Order confirmation is displayed" in feature


def test_export_to_playwright_ts():
    spec = export_to_playwright_ts(SAMPLE_MD, suite_name="Checkout Suite")
    assert "import { test, expect } from '@playwright/test';" in spec
    assert "test.describe('Checkout Suite'" in spec
    assert "test('[TC-01] Guest checkout with valid card'" in spec
    assert "await test.step('Step 1: Open checkout'" in spec


def test_score_test_suite():
    report = score_test_suite(SAMPLE_MD)
    assert report["total_cases"] == 3
    assert report["completeness_pct"] == 100
    assert report["breakdown"]["security_or_boundary"] >= 1
    assert report["score"] >= 75


def test_export_to_csv_and_json():
    csv_out = export_to_csv(SAMPLE_MD)
    assert "Test Case ID" in csv_out
    assert "TC-02" in csv_out

    parsed = json.loads(export_to_json(SAMPLE_MD))
    assert parsed["count"] == 3
    assert parsed["test_cases"][1]["Test Case ID"] == "TC-02"


def test_real_repo_sample_markdown_exports():
    sample_path = Path("scratch/generated_test_cases_KAN-4.md")
    if sample_path.exists():
        md = sample_path.read_text(encoding="utf-8")
        rows = parse_markdown_test_cases(md)
        assert len(rows) > 0
        gherkin = export_to_gherkin(md, feature_name="KAN-4")
        assert "Scenario:" in gherkin
        pw = export_to_playwright_ts(md, suite_name="KAN-4")
        assert "test.describe('KAN-4'" in pw
        score = score_test_suite(md)
        assert score["score"] > 0
