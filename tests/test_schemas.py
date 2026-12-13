"""P1-01.03: five-tool schema samples and rejection cases."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from unilike.dto import EndorseInput, EndorsementRecord
from unilike.errors import ErrorCode, ErrorResponse
from unilike.schemas.mcp_tools import TOOL_NAMES, expand_tool_schema, validate_tool_payload

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "mcp"


@pytest.mark.parametrize("tool_name", TOOL_NAMES)
def test_valid_input_and_output_samples(tool_name: str) -> None:
    input_path = FIXTURES / "valid" / f"{tool_name}.input.json"
    output_path = FIXTURES / "valid" / f"{tool_name}.output.json"
    with input_path.open(encoding="utf-8") as handle:
        input_payload = json.load(handle)
    with output_path.open(encoding="utf-8") as handle:
        output_payload = json.load(handle)

    assert validate_tool_payload(tool_name, "inputSchema", input_payload).ok
    assert validate_tool_payload(tool_name, "outputSchema", output_payload).ok
    assert "owner_id" not in expand_tool_schema(tool_name, "inputSchema").get(
        "properties", {}
    )


def test_rejects_forged_owner_id() -> None:
    payload = json.loads(
        (FIXTURES / "invalid" / "endorse_with_owner_id.json").read_text(encoding="utf-8")
    )
    result = validate_tool_payload("unilike_endorse", "inputSchema", payload)
    assert not result.ok


def test_rejects_client_supplied_source_type() -> None:
    payload = json.loads(
        (FIXTURES / "invalid" / "endorse_with_source_type.json").read_text(
            encoding="utf-8"
        )
    )
    result = validate_tool_payload("unilike_endorse", "inputSchema", payload)
    assert not result.ok
    with pytest.raises(ValidationError):
        EndorseInput.model_validate(payload)


def test_rejects_illegal_dimension() -> None:
    payload = json.loads(
        (FIXTURES / "invalid" / "endorse_illegal_dimension.json").read_text(
            encoding="utf-8"
        )
    )
    result = validate_tool_payload("unilike_endorse", "inputSchema", payload)
    assert not result.ok
    with pytest.raises(ValidationError):
        EndorseInput.model_validate(payload)


def test_rejects_non_private_visibility() -> None:
    payload = json.loads(
        (FIXTURES / "invalid" / "record_non_private_visibility.json").read_text(
            encoding="utf-8"
        )
    )
    result = validate_tool_payload("unilike_get", "outputSchema", payload)
    assert not result.ok
    with pytest.raises(ValidationError):
        EndorsementRecord.model_validate(payload)


def test_rejects_search_limit_over_max() -> None:
    payload = json.loads(
        (FIXTURES / "invalid" / "search_limit_too_high.json").read_text(encoding="utf-8")
    )
    result = validate_tool_payload("unilike_search", "inputSchema", payload)
    assert not result.ok


def test_error_codes_cover_contract() -> None:
    required = {
        "INVALID_ARGUMENT",
        "INVALID_CURSOR",
        "UNAUTHENTICATED",
        "FORBIDDEN",
        "NOT_FOUND",
        "CONFLICT",
        "OBJECT_UNRESOLVED",
        "APPROVAL_REQUIRED",
        "BUSY",
    }
    assert required.issubset({code.value for code in ErrorCode})
    body = ErrorResponse.model_validate(
        {
            "error": {
                "code": "FORBIDDEN",
                "message": "denied",
                "request_id": "req-1",
                "retryable": False,
            }
        }
    )
    assert body.error.code is ErrorCode.FORBIDDEN
