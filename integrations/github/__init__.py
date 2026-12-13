"""GitHub adapter surface — implementation lives in unilike.github."""

from unilike.github import (
    GitHubClient,
    GitHubClientError,
    ParsedStar,
    StarImportService,
    parse_starred_page,
)

__all__ = [
    "GitHubClient",
    "GitHubClientError",
    "ParsedStar",
    "StarImportService",
    "parse_starred_page",
]
