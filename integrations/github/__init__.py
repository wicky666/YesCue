"""GitHub adapter surface — implementation lives in yescue.github."""

from yescue.github import (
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
