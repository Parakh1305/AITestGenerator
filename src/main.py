"""
main.py

CLI entrypoint: parses an OpenAPI spec, generates test cases per endpoint via
Claude, and writes one RestAssured Java test class per API tag.

Usage:
    python src/main.py --spec examples/sample_openapi.yaml --out output/
"""

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from spec_parser import load_spec, parse_endpoints, group_by_tag, get_base_url
from test_generator import SYSTEM_PROMPT, build_user_prompt
from claude_client import ClaudeTestCaseClient
from gemini_client import GeminiTestCaseClient
from java_renderer import render_test_class
from playwright_renderer import render_test_file as render_playwright_file


def main():
    load_dotenv()

    parser = argparse.ArgumentParser(description="Generate RestAssured tests from an OpenAPI spec via Claude.")
    parser.add_argument("--spec", required=True, help="Path to OpenAPI YAML/JSON spec")
    parser.add_argument("--out", default="output/", help="Output directory for generated test files")
    parser.add_argument(
        "--framework",
        choices=["restassured", "playwright"],
        default="restassured",
        help="Target test framework/language: restassured (Java) or playwright (TypeScript)",
    )
    parser.add_argument(
        "--provider",
        choices=["gemini", "claude"],
        default="gemini",
        help="Which LLM provider to use for test case generation (gemini is free-tier friendly)",
    )
    parser.add_argument(
        "--base-url",
        default=None,
        help="Override the API base URL to test against. If omitted, uses the 'servers' field from the spec, or a placeholder.",
    )
    parser.add_argument(
        "--bearer-token",
        default=None,
        help="Adds an 'Authorization: Bearer <token>' header to all generated tests.",
    )
    parser.add_argument(
        "--api-key-header",
        default=None,
        help="Header name for an API key auth scheme, e.g. 'X-API-Key'. Must be used with --api-key-value.",
    )
    parser.add_argument(
        "--api-key-value",
        default=None,
        help="Value for the API key header set by --api-key-header.",
    )
    parser.add_argument(
        "--header",
        action="append",
        default=[],
        metavar="'Name: Value'",
        help="Add an arbitrary header to every generated test. Repeatable, e.g. --header 'X-Env: staging' --header 'X-Client-Id: 123'",
    )
    args = parser.parse_args()

    required_key = "GEMINI_API_KEY" if args.provider == "gemini" else "ANTHROPIC_API_KEY"
    if not os.environ.get(required_key):
        print(f"ERROR: {required_key} not set. Copy .env.example to .env and add your key.", file=sys.stderr)
        sys.exit(1)

    if bool(args.api_key_header) != bool(args.api_key_value):
        print("ERROR: --api-key-header and --api-key-value must be used together.", file=sys.stderr)
        sys.exit(1)

    auth_headers: dict[str, str] = {}
    if args.bearer_token:
        auth_headers["Authorization"] = f"Bearer {args.bearer_token}"
    if args.api_key_header and args.api_key_value:
        auth_headers[args.api_key_header] = args.api_key_value
    for raw_header in args.header:
        if ":" not in raw_header:
            print(f"ERROR: --header must be in 'Name: Value' format, got: {raw_header!r}", file=sys.stderr)
            sys.exit(1)
        name, _, value = raw_header.partition(":")
        auth_headers[name.strip()] = value.strip()

    if auth_headers:
        print(f"Auth/custom headers set: {list(auth_headers.keys())}")

    os.makedirs(args.out, exist_ok=True)

    spec = load_spec(args.spec)
    endpoints = parse_endpoints(spec)
    grouped = group_by_tag(endpoints)

    base_url = args.base_url or get_base_url(spec) or "https://api.example.com"
    print(f"Target base URL: {base_url}")

    client = GeminiTestCaseClient() if args.provider == "gemini" else ClaudeTestCaseClient()
    report = {"spec": args.spec, "tags": {}}

    for tag, tag_endpoints in grouped.items():
        all_test_cases = []
        for endpoint in tag_endpoints:
            print(f"Generating test cases for {endpoint.method} {endpoint.path} ...")
            user_prompt = build_user_prompt(endpoint)
            test_cases = client.generate_test_cases(SYSTEM_PROMPT, user_prompt)
            all_test_cases.extend(test_cases)

        if args.framework == "playwright":
            source = render_playwright_file(tag, all_test_cases, base_url=base_url, auth_headers=auth_headers)
            out_path = os.path.join(args.out, f"{tag.replace(' ', '').lower()}.spec.ts")
        else:
            source = render_test_class(tag, all_test_cases, base_url=base_url, auth_headers=auth_headers)
            out_path = os.path.join(args.out, f"{tag.replace(' ', '')}ApiTest.java")

        with open(out_path, "w") as f:
            f.write(source)

        report["tags"][tag] = {
            "endpoints_covered": len(tag_endpoints),
            "test_cases_generated": len(all_test_cases),
            "output_file": out_path,
        }
        print(f"  -> {len(all_test_cases)} test cases written to {out_path}")

    report_path = os.path.join(args.out, "generation_report.json")
    with open(report_path, "w") as f:
        json.dump(report, f, indent=2)

    print(f"\nDone. Report written to {report_path}")


if __name__ == "__main__":
    main()
