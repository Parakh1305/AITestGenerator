"""
spec_parser.py

Parses an OpenAPI (YAML/JSON) spec into a simplified list of endpoint
descriptors that are easy to feed into a prompt template.
"""

import json
import yaml
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Endpoint:
    operation_id: str
    method: str
    path: str
    tag: str
    summary: str
    parameters: list[dict[str, Any]] = field(default_factory=list)
    request_schema: dict[str, Any] | None = None
    responses: dict[str, Any] = field(default_factory=dict)


def _resolve_ref(ref: str, spec: dict[str, Any]) -> dict[str, Any]:
    """Resolve a local $ref like '#/components/schemas/Pet'."""
    parts = ref.lstrip("#/").split("/")
    node = spec
    for p in parts:
        node = node[p]
    return node


def _resolve_schema(schema: dict[str, Any] | None, spec: dict[str, Any]) -> dict[str, Any] | None:
    if schema is None:
        return None
    if "$ref" in schema:
        return _resolve_schema(_resolve_ref(schema["$ref"], spec), spec)
    if schema.get("type") == "array" and "items" in schema:
        resolved_items = _resolve_schema(schema["items"], spec)
        return {**schema, "items": resolved_items}
    return schema


def get_base_url(spec: dict[str, Any]) -> str | None:
    """Extract the first server URL declared in the OpenAPI spec, if any."""
    servers = spec.get("servers", [])
    if servers and "url" in servers[0]:
        return servers[0]["url"]
    return None


def load_spec(path: str) -> dict[str, Any]:
    with open(path, "r") as f:
        if path.endswith(".json"):
            return json.load(f)
        return yaml.safe_load(f)


def parse_endpoints(spec: dict[str, Any]) -> list[Endpoint]:
    endpoints: list[Endpoint] = []

    for path, path_item in spec.get("paths", {}).items():
        for method, operation in path_item.items():
            if method.lower() not in ("get", "post", "put", "patch", "delete"):
                continue

            tag = (operation.get("tags") or ["Default"])[0]

            request_schema = None
            request_body = operation.get("requestBody")
            if request_body:
                content = request_body.get("content", {})
                json_content = content.get("application/json", {})
                request_schema = _resolve_schema(json_content.get("schema"), spec)

            responses = {}
            for status_code, resp in operation.get("responses", {}).items():
                resp_schema = None
                content = resp.get("content", {})
                json_content = content.get("application/json", {})
                if json_content:
                    resp_schema = _resolve_schema(json_content.get("schema"), spec)
                responses[status_code] = {
                    "description": resp.get("description", ""),
                    "schema": resp_schema,
                }

            endpoints.append(
                Endpoint(
                    operation_id=operation.get("operationId", f"{method}_{path}"),
                    method=method.upper(),
                    path=path,
                    tag=tag,
                    summary=operation.get("summary", ""),
                    parameters=operation.get("parameters", []),
                    request_schema=request_schema,
                    responses=responses,
                )
            )

    return endpoints


def group_by_tag(endpoints: list[Endpoint]) -> dict[str, list[Endpoint]]:
    grouped: dict[str, list[Endpoint]] = {}
    for ep in endpoints:
        grouped.setdefault(ep.tag, []).append(ep)
    return grouped
