"""Load, expand, and validate MCP tool schemas from the design contract."""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from jsonschema import Draft202012Validator
from jsonschema.exceptions import ValidationError
from referencing import Registry, Resource

Direction = Literal["inputSchema", "outputSchema"]

TOOL_NAMES: tuple[str, ...] = (
    "unilike_endorse",
    "unilike_revoke",
    "unilike_get",
    "unilike_search",
    "unilike_get_profile",
    "unilike_discover",
)


def design_schema_path() -> Path:
    """Absolute path to docs/design/mcp-tools.json."""
    from unilike.paths import find_project_root

    return find_project_root() / "docs" / "design" / "mcp-tools.json"


@lru_cache(maxsize=1)
def load_mcp_tools_document() -> dict[str, Any]:
    path = design_schema_path()
    with path.open(encoding="utf-8") as handle:
        document = json.load(handle)
    if not isinstance(document, dict):
        raise TypeError("mcp-tools.json must be an object")
    return document


def _resolve_refs(node: Any, defs: dict[str, Any], stack: tuple[str, ...] = ()) -> Any:
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str) and ref.startswith("#/$defs/"):
            key = ref.split("/")[-1]
            if key in stack:
                raise ValueError(f"Circular $ref involving {key}")
            if key not in defs:
                raise KeyError(f"Unknown $ref {ref}")
            return _resolve_refs(copy.deepcopy(defs[key]), defs, (*stack, key))
        return {
            key: _resolve_refs(value, defs, stack)
            for key, value in node.items()
            if key != "$defs"
        }
    if isinstance(node, list):
        return [_resolve_refs(item, defs, stack) for item in node]
    return node


def expand_tool_schema(tool_name: str, direction: Direction) -> dict[str, Any]:
    """Return a standalone Draft 2020-12 schema for one tool input or output."""
    if tool_name not in TOOL_NAMES:
        raise KeyError(f"Unknown tool {tool_name}")
    document = load_mcp_tools_document()
    defs = document.get("$defs", {})
    tool = document["properties"][tool_name]["properties"][direction]
    expanded = _resolve_refs(copy.deepcopy(tool), defs)
    expanded["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    return expanded


@dataclass(frozen=True)
class ValidationResult:
    ok: bool
    error: str | None = None


def _format_validator(schema: dict[str, Any]) -> Draft202012Validator:
    resource = Resource.from_contents(schema)
    registry = Registry().with_resource(resource.id() or "", resource)
    return Draft202012Validator(schema, registry=registry)


def validate_tool_payload(
    tool_name: str,
    direction: Direction,
    payload: dict[str, Any],
) -> ValidationResult:
    schema = expand_tool_schema(tool_name, direction)
    validator = _format_validator(schema)
    try:
        validator.validate(payload)
    except ValidationError as exc:
        return ValidationResult(ok=False, error=exc.message)
    return ValidationResult(ok=True)


def validate_envelope(envelope: dict[str, Any]) -> ValidationResult:
    """Validate the design envelope used by Genesis static checks."""
    document = load_mcp_tools_document()
    validator = _format_validator(document)
    try:
        validator.validate(envelope)
    except ValidationError as exc:
        return ValidationResult(ok=False, error=exc.message)
    return ValidationResult(ok=True)
