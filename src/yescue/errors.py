"""Shared API and MCP error codes."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field


class ErrorCode(StrEnum):
    INVALID_ARGUMENT = "INVALID_ARGUMENT"
    INVALID_CURSOR = "INVALID_CURSOR"
    UNAUTHENTICATED = "UNAUTHENTICATED"
    FORBIDDEN = "FORBIDDEN"
    NOT_FOUND = "NOT_FOUND"
    CONFLICT = "CONFLICT"
    OBJECT_UNRESOLVED = "OBJECT_UNRESOLVED"
    APPROVAL_REQUIRED = "APPROVAL_REQUIRED"
    BUSY = "BUSY"
    RATE_LIMITED = "RATE_LIMITED"
    GITHUB_AUTH_REQUIRED = "GITHUB_AUTH_REQUIRED"
    GITHUB_UNAVAILABLE = "GITHUB_UNAVAILABLE"
    INTERNAL = "INTERNAL"


class ErrorBody(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: ErrorCode
    message: str
    request_id: str
    retryable: bool = False
    retry_at: str | None = None
    approval_request_id: str | None = None


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error: ErrorBody = Field(...)


HTTP_STATUS_BY_CODE: dict[ErrorCode, int] = {
    ErrorCode.INVALID_ARGUMENT: 422,
    ErrorCode.INVALID_CURSOR: 400,
    ErrorCode.UNAUTHENTICATED: 401,
    ErrorCode.FORBIDDEN: 403,
    ErrorCode.NOT_FOUND: 404,
    ErrorCode.CONFLICT: 409,
    ErrorCode.OBJECT_UNRESOLVED: 422,
    ErrorCode.APPROVAL_REQUIRED: 202,
    ErrorCode.BUSY: 409,
    ErrorCode.RATE_LIMITED: 429,
    ErrorCode.GITHUB_AUTH_REQUIRED: 424,
    ErrorCode.GITHUB_UNAVAILABLE: 503,
    ErrorCode.INTERNAL: 500,
}
