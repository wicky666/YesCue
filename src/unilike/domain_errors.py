"""Domain errors mapped to shared ErrorCode values."""

from __future__ import annotations

from unilike.errors import ErrorCode


class DomainError(Exception):
    code: ErrorCode = ErrorCode.INTERNAL
    retryable: bool = False

    def __init__(self, message: str, *, retryable: bool | None = None) -> None:
        super().__init__(message)
        if retryable is not None:
            self.retryable = retryable


class InvalidArgument(DomainError):
    code = ErrorCode.INVALID_ARGUMENT


class NotFound(DomainError):
    code = ErrorCode.NOT_FOUND


class Forbidden(DomainError):
    code = ErrorCode.FORBIDDEN


class Conflict(DomainError):
    code = ErrorCode.CONFLICT


class Unauthenticated(DomainError):
    code = ErrorCode.UNAUTHENTICATED


class ApprovalRequired(DomainError):
    code = ErrorCode.APPROVAL_REQUIRED

    def __init__(self, message: str, *, request_id: str) -> None:
        super().__init__(message)
        self.request_id = request_id


class Busy(DomainError):
    code = ErrorCode.BUSY
    retryable = True


class ObjectUnresolved(DomainError):
    code = ErrorCode.OBJECT_UNRESOLVED
