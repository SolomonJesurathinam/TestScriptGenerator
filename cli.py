#!/usr/bin/env python3
"""
Headless CLI for TestScriptGenerator.

Convert generated Markdown test suites to Gherkin (.feature), Playwright (.spec.ts), CSV, JSON,
or compute a QA Coverage Quality Score (0-100):
    python cli.py --input scratch/generated_test_cases_KAN-4.md --format playwright --out checkout.spec.ts
    python cli.py --input scratch/generated_test_cases_KAN-4.md --format gherkin --out suite.feature
    python cli.py --input scratch/generated_test_cases_KAN-4.md --score
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from backend.exporters import (
    export_to_csv,
    export_to_gherkin,
    export_to_json,
    export_to_playwright_ts,
    score_test_suite,
)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="TestScriptGenerator Headless CLI Exporter & Quality Scorer")
    parser.add_argument("--input", required=True, help="Path to Markdown test cases file")
    parser.add_argument(
        "--format",
        choices=["gherkin", "playwright", "csv", "json"],
        default="gherkin",
        help="Target export format",
    )
    parser.add_argument("--feature", default="Generated QA Test Suite", help="Feature / suite name")
    parser.add_argument("--score", action="store_true", help="Print QA coverage & quality score JSON")
    parser.add_argument("--out", help="Output file path (prints to stdout if omitted)")
    args = parser.parse_args(argv)

    src = Path(args.input)
    if not src.exists():
        print(f"Error: input file not found: {src}", file=sys.stderr)
        return 1

    md_text = src.read_text(encoding="utf-8")

    if args.score:
        print(json.dumps(score_test_suite(md_text), indent=2))
        return 0

    if args.format == "gherkin":
        output = export_to_gherkin(md_text, feature_name=args.feature)
    elif args.format == "playwright":
        output = export_to_playwright_ts(md_text, suite_name=args.feature)
    elif args.format == "csv":
        output = export_to_csv(md_text)
    else:
        output = export_to_json(md_text)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Exported {args.format} suite to: {out_path}")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
