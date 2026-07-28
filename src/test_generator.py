"""
test_generator.py

Builds the prompt sent to Claude for a given endpoint, and defines the
expected structured JSON response format Claude should return, describing
test cases (not yet rendered as Java — that happens in main.py).
"""

import json
from spec_parser import Endpoint

SYSTEM_PROMPT = """You are a senior SDET generating API test case designs.
Given an OpenAPI endpoint definition, produce a JSON array of test cases
covering:
- positive / happy-path scenarios
- negative scenarios (invalid types, missing required fields, malformed input)
- boundary / edge cases (empty strings, min/max length, nulls, extreme numbers)
- authorization / status-code assertions where relevant

Respond with ONLY a JSON array (no prose, no markdown fences). Each item must
have this exact shape:

{
  "test_name": "camelCase or PascalCase-friendly test method name, e.g. testGetPetById_NotFound",
  "category": "positive | negative | boundary | auth",
  "description": "one sentence describing what this test verifies",
  "request": {
    "method": "GET|POST|PUT|PATCH|DELETE",
    "path": "the path with placeholder values filled in where needed, e.g. /pets/9999",
    "path_params": {"petId": 9999},
    "query_params": {"limit": 5},
    "body": null or a JSON object representing the request body to send
  },
  "expected_status": 200,
  "assertions": ["short bullet describing what the response should be checked for", "..."]
}
"""


def build_user_prompt(endpoint: Endpoint) -> str:
    payload = {
        "operation_id": endpoint.operation_id,
        "method": endpoint.method,
        "path": endpoint.path,
        "summary": endpoint.summary,
        "parameters": endpoint.parameters,
        "request_schema": endpoint.request_schema,
        "responses": endpoint.responses,
    }
    return (
        "Generate test cases for this endpoint. Aim for 4-7 test cases that "
        "give solid coverage without redundancy.\n\n"
        f"Endpoint definition (JSON):\n{json.dumps(payload, indent=2)}"
    )
