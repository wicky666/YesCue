"""Map domain errors to API error envelopes."""

from __future__ import annotations

from uuid import uuid4

from fastapi import Request
from fastapi.responses import JSONResponse

from unilike.domain_errors import DomainError
from unilike.errors import HTTP_STATUS_BY_CODE, ErrorCode
from unilike.api.cursors import InvalidCursor


def error_response(
    code: ErrorCode,
    message: str,
    *,
    request_id: str | None = None,
    retryable: bool = False,
    status_override: int | None = None,
) -> JSONResponse:
    status = status_override or HTTP_STATUS_BY_CODE.get(code, 500)
    return JSONResponse(
        status_code=status,
        content={
            "error": {
                "code": code.value,
                "message": message,
                "request_id": request_id or str(uuid4()),
                "retryable": retryable,
            }
        },
        headers={"Cache-Control": "no-store"},
    )


async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
    return error_response(exc.code, str(exc), retryable=exc.retryable)


async def invalid_cursor_handler(_request: Request, exc: InvalidCursor) -> JSONResponse:
    return error_response(ErrorCode.INVALID_CURSOR, str(exc), status_override=400)
