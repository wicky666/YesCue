"""GitHub import specific errors."""

from __future__ import annotations

from unilike.domain_errors import DomainError
from unilike.errors import ErrorCode


class GitHubClientError(DomainError):
    code = ErrorCode.INTERNAL


class GitHubAuthError(GitHubClientError):
    code = ErrorCode.UNAUTHENTICATED


class GitHubForbiddenError(GitHubClientError):
    code = ErrorCode.FORBIDDEN


class GitHubRateLimitError(GitHubClientError):
    code = ErrorCode.RATE_LIMITED
    retryable = True

    def __init__(self, message: str, *, retry_after: float) -> None:
        super().__init__(message, retryable=True)
        self.retry_after = retry_after


class GitHubRedirectError(GitHubClientError):
    code = ErrorCode.INVALID_ARGUMENT


class MissingCredentialError(GitHubClientError):
    code = ErrorCode.UNAUTHENTICATED
