"""
Multi-format QA test case exporters & coverage quality scorer.

Supports converting GraphRAG-generated Markdown tables into:
- Cucumber Gherkin (.feature)
- Typed Playwright Test Skeleton (.spec.ts)
- TestRail / Jira CSV (.csv)
- Structured JSON (.json)
- Automated QA Coverage & Quality Score (0-100)
"""
from __future__ import annotations

import csv
import io
import json
import re
from typing import Any, Dict, List


def parse_markdown_test_cases(md_text: str) -> List[Dict[str, str]]:
    """Parse Markdown test case tables into normalized list-of-dict records."""
    if not md_text or not md_text.strip():
        return []

    records: List[Dict[str, str]] = []
    lines = [line.strip() for line in md_text.splitlines()]
    current_section = "General"
    headers: List[str] = []

    for line in lines:
        if line.startswith("#"):
            current_section = line.lstrip("#").strip() or current_section
            headers = []
            continue

        if not line.startswith("|"):
            headers = []
            continue

        if re.match(r"^\|[\s:\-\|]+$", line):
            continue

        cells = [
            re.sub(r"\s*<br\s*/?>\s*", "\n", c.strip(), flags=re.IGNORECASE)
            for c in line.split("|")[1:-1]
        ]
        if not cells:
            continue

        if not headers:
            headers = [h.strip() or f"col_{idx}" for idx, h in enumerate(cells)]
            continue

        row_dict: Dict[str, str] = {"Section": current_section}
        for idx, h in enumerate(headers):
            row_dict[h] = cells[idx] if idx < len(cells) else ""
        records.append(row_dict)

    return records


def _pick(row: Dict[str, str], candidates: List[str], default: str = "") -> str:
    lower_map = {k.lower(): v for k, v in row.items()}
    for c in candidates:
        for k, v in lower_map.items():
            if c in k and str(v).strip():
                return str(v).strip()
    return default


def export_to_gherkin(md_text: str, feature_name: str = "Generated QA Test Suite") -> str:
    """Convert Markdown test cases into a clean Cucumber Gherkin .feature file."""
    records = parse_markdown_test_cases(md_text)
    lines = [f"Feature: {feature_name}", ""]

    if not records:
        lines.append("  Scenario: Review generated test guidance")
        lines.append("    Given the requirement specification is available")
        lines.append("    Then verify the acceptance criteria manually")
        return "\n".join(lines) + "\n"

    for idx, row in enumerate(records, start=1):
        tc_id = _pick(row, ["id", "case"], f"TC-{idx:02d}")
        title = _pick(row, ["title", "scenario", "summary", "description", "name"], f"Test Case {idx}")
        precond = _pick(row, ["precondition", "given", "setup"], "the application is ready")
        steps_raw = _pick(row, ["step", "action", "when"], "the user executes the test flow")
        expected = _pick(row, ["expected", "result", "then", "outcome"], "the system behaves as specified")
        priority = _pick(row, ["priority", "severity", "type"], "").lower()

        if priority:
            safe_tag = re.sub(r"[^a-z0-9_-]+", "_", priority).strip("_")
            if safe_tag:
                lines.append(f"  @{safe_tag}")
        lines.append(f"  Scenario: [{tc_id}] {title.splitlines()[0]}")
        lines.append(f"    Given {precond.splitlines()[0]}")

        step_lines = [s.strip() for s in steps_raw.splitlines() if s.strip()]
        for s_idx, step in enumerate(step_lines):
            clean_step = re.sub(r"^\d+[\.\)]\s*", "", step)
            keyword = "When" if s_idx == 0 else "And"
            lines.append(f"    {keyword} {clean_step}")

        exp_lines = [e.strip() for e in expected.splitlines() if e.strip()]
        for e_idx, exp in enumerate(exp_lines):
            clean_exp = re.sub(r"^\d+[\.\)]\s*", "", exp)
            keyword = "Then" if e_idx == 0 else "And"
            lines.append(f"    {keyword} {clean_exp}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def _esc_ts(text: str) -> str:
    return text.replace("\\", "\\\\").replace("'", "\\'")


def export_to_playwright_ts(md_text: str, suite_name: str = "Generated QA Suite") -> str:
    """Convert Markdown test cases into a typed Playwright (.spec.ts) test skeleton."""
    records = parse_markdown_test_cases(md_text)
    lines = [
        "import { test, expect } from '@playwright/test';",
        "",
        f"test.describe('{_esc_ts(suite_name)}', () => {{",
    ]

    for idx, row in enumerate(records, start=1):
        tc_id = _pick(row, ["id", "case"], f"TC-{idx:02d}")
        title = _pick(row, ["title", "scenario", "summary", "description", "name"], f"Test Case {idx}").splitlines()[0]
        precond = _pick(row, ["precondition", "given", "setup"], "")
        steps_raw = _pick(row, ["step", "action", "when"], "")
        expected = _pick(row, ["expected", "result", "then", "outcome"], "Verify expected outcome")

        lines.append(f"  test('[{_esc_ts(tc_id)}] {_esc_ts(title)}', async ({{ page }}) => {{")
        if precond:
            lines.append(f"    // Precondition: {precond.splitlines()[0]}")
        for s_idx, step in enumerate([s.strip() for s in steps_raw.splitlines() if s.strip()], start=1):
            clean_step = re.sub(r"^\d+[\.\)]\s*", "", step)
            lines.append(f"    await test.step('Step {s_idx}: {_esc_ts(clean_step)}', async () => {{")
            lines.append("      // TODO: implement Playwright action")
            lines.append("    });")
        lines.append(f"    await test.step('Verify: {_esc_ts(expected.splitlines()[0])}', async () => {{")
        lines.append("      // TODO: add Playwright assertion, e.g. await expect(page).toHaveURL(...);")
        lines.append("    });")
        lines.append("  });")
        lines.append("")

    lines.append("});")
    return "\n".join(lines) + "\n"


def score_test_suite(md_text: str) -> Dict[str, Any]:
    """
    Evaluate a generated test suite (0-100) across completeness and QA coverage dimensions:
    - Happy path coverage
    - Edge / negative / error coverage
    - Security / auth / boundary coverage
    - Step & expected-result completeness
    """
    records = parse_markdown_test_cases(md_text)
    if not records:
        return {
            "score": 0,
            "total_cases": 0,
            "breakdown": {"happy_path": 0, "edge_or_negative": 0, "security_or_boundary": 0},
            "completeness_pct": 0,
            "suggestions": ["No structured Markdown test case tables detected."],
        }

    happy = 0
    edge_neg = 0
    sec_bound = 0
    complete_rows = 0

    for row in records:
        blob = " ".join(str(v) for v in row.values()).lower()
        has_steps = bool(_pick(row, ["step", "action", "when"]))
        has_exp = bool(_pick(row, ["expected", "result", "then", "outcome"]))
        if has_steps and has_exp:
            complete_rows += 1

        if any(k in blob for k in ("invalid", "error", "fail", "reject", "expired", "empty", "negative", "edge", "ec-")):
            edge_neg += 1
        elif any(k in blob for k in ("valid", "success", "happy", "hp-", "positive")):
            happy += 1
        else:
            happy += 1

        if any(k in blob for k in ("security", "xss", "sql", "csrf", "pci", "auth", "permission", "unauthorized", "limit", "max", "boundary", "timeout")):
            sec_bound += 1

    completeness_pct = round((complete_rows / len(records)) * 100)
    score = 0
    score += min(30, round(completeness_pct * 0.30))
    score += 20 if happy >= 1 else 0
    score += 25 if edge_neg >= 2 else (15 if edge_neg == 1 else 0)
    score += 15 if sec_bound >= 1 else 0
    score += 10 if len(records) >= 5 else round((len(records) / 5) * 10)

    suggestions = []
    if edge_neg < 2:
        suggestions.append("Add more negative/edge-case scenarios (invalid inputs, empty states, expired tokens).")
    if sec_bound == 0:
        suggestions.append("Include at least one security, authorization, or boundary-limit scenario.")
    if completeness_pct < 100:
        suggestions.append("Ensure every test case includes explicit Steps and Expected Results.")

    return {
        "score": min(100, score),
        "total_cases": len(records),
        "breakdown": {
            "happy_path": happy,
            "edge_or_negative": edge_neg,
            "security_or_boundary": sec_bound,
        },
        "completeness_pct": completeness_pct,
        "suggestions": suggestions,
    }


def export_to_csv(md_text: str) -> str:
    """Convert Markdown test cases into TestRail/Jira-importable CSV text."""
    records = parse_markdown_test_cases(md_text)
    if not records:
        return 'Section,Content\nGeneral,""\n'

    fieldnames: List[str] = []
    for r in records:
        for k in r.keys():
            if k not in fieldnames:
                fieldnames.append(k)

    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    for r in records:
        writer.writerow(r)
    return buf.getvalue()


def export_to_json(md_text: str) -> str:
    """Convert Markdown test cases into pretty-printed JSON."""
    records = parse_markdown_test_cases(md_text)
    return json.dumps({"count": len(records), "test_cases": records}, indent=2, ensure_ascii=False)
