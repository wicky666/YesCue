"""Read-only GitHub API client for starring import."""

from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from urllib.parse import urlencode

from yescue.github.clock import Clock
from yescue.github.errors import (
    GitHubAuthError,
    GitHubClientError,
    GitHubForbiddenError,
    GitHubRateLimitError,
    MissingCredentialError,
)
from yescue.github.parse import ParsedStar, parse_link_next, parse_starred_page
from yescue.github.transport import HttpResponse, HttpxTransport, Transport

API_VERSION = "2022-11-28"
STAR_ACCEPT = "application/vnd.github.star+json"
USER_AGENT = "YesCue-local-import/0.1"
MAX_PAGE_RETRIES = 3
DEFAULT_PER_PAGE = 100


@dataclass(frozen=True)
class AccountPreview:
    github_user_id: str
    login: str
    scopes: tuple[str, ...]
    api_version: str


class GitHubClient:
    def __init__(
        self,
        token: str | None = None,
        *,
        transport: Transport | None = None,
        clock: Clock | None = None,
        bound_user_id: str | None = None,
    ) -> None:
        self.token = (token if token is not None else os.environ.get("YESCUE_GITHUB_TOKEN", "")).strip()
        self.transport = transport or HttpxTransport()
        self.clock = clock or Clock()
        self.bound_user_id = bound_user_id
        self._owns_transport = transport is None

    def close(self) -> None:
        if self._owns_transport and hasattr(self.transport, "close"):
            self.transport.close()  # type: ignore[attr-defined]

    def require_token(self) -> str:
        if not self.token:
            raise MissingCredentialError("YESCUE_GITHUB_TOKEN is not configured")
        return self.token

    def _headers(self, *, accept: str = "application/vnd.github+json") -> dict[str, str]:
        token = self.require_token()
        return {
            "Authorization": f"Bearer {token}",
            "Accept": accept,
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }

    def preview_account(self) -> AccountPreview:
        response = self._request("GET", "https://api.github.com/user")
        body = response.json_body
        if not isinstance(body, dict) or body.get("id") is None:
            raise GitHubClientError("Unexpected /user payload")
        user_id = str(body["id"])
        if self.bound_user_id and user_id != self.bound_user_id:
            raise GitHubAuthError(
                f"Token user {user_id} does not match bound GitHub id {self.bound_user_id}"
            )
        oauth_scopes = response.headers.get("x-oauth-scopes", "")
        scopes = tuple(s.strip() for s in oauth_scopes.split(",") if s.strip())
        return AccountPreview(
            github_user_id=user_id,
            login=str(body.get("login") or ""),
            scopes=scopes,
            api_version=API_VERSION,
        )

    def iter_starred_pages(
        self,
        *,
        per_page: int = DEFAULT_PER_PAGE,
        cancel_check: Any | None = None,
    ):
        query = urlencode(
            {"per_page": per_page, "sort": "created", "direction": "asc"}
        )
        next_url: str | None = f"https://api.github.com/user/starred?{query}"
        page_index = 0
        while next_url:
            if cancel_check is not None and cancel_check():
                return
            response = self._request(
                "GET",
                next_url,
                accept=STAR_ACCEPT,
            )
            stars = parse_starred_page(response.json_body)
            page_index += 1
            yield page_index, stars, next_url
            next_url = parse_link_next(response.headers.get("link"))
            if next_url and not next_url.startswith("https://api.github.com/"):
                from yescue.github.errors import GitHubRedirectError

                raise GitHubRedirectError(f"Refusing next link host: {next_url}")
            # Raise before fetching a bad host so callers never follow it.

    def check_starred(self, owner: str, repo: str) -> bool:
        """
        Return True if starred, False if not.

        Callers must already confirm the repository is public and reachable;
        a bare 404 is otherwise ambiguous per GitHub's API.
        """
        url = f"https://api.github.com/user/starred/{owner}/{repo}"
        response = self._request_raw("GET", url, accept="application/vnd.github+json")
        if response.status_code == 204:
            return True
        if response.status_code == 404:
            return False
        if response.status_code == 401:
            raise GitHubAuthError("GitHub authentication failed")
        if response.status_code in {403, 429}:
            self._raise_rate_or_forbidden(response)
        raise GitHubClientError(f"Unexpected star check status {response.status_code}")


    def public_repository(self, name: str) -> dict[str, Any] | None:
        import re
        if not re.fullmatch(r"[a-zA-Z0-9-]{1,39}/[a-zA-Z0-9_.-]{1,100}", name):
            return None
        if name.split("/")[1] in (".", ".."):
            return None
        response = self._request_raw("GET", f"https://api.github.com/repos/{name}")
        if response.status_code == 401:
            raise GitHubAuthError("GitHub authentication failed")
        if response.status_code in (403, 429):
            self._raise_rate_or_forbidden(response)
        if response.status_code >= 500:
            raise GitHubClientError("GitHub is temporarily unavailable")
        repo = response.json_body
        if response.status_code != 200 or not isinstance(repo, dict) or repo.get("private") is not False:
            return None
        if str(repo.get("full_name")).lower() != name.lower() or not str(repo.get("id", "")).isdigit():
            return None
        return repo

    def get_repository(self, repo_id: str) -> dict[str, Any] | None:
        response = self._request_raw(
            "GET",
            f"https://api.github.com/repositories/{repo_id}",
        )
        if response.status_code == 200 and isinstance(response.json_body, dict):
            return response.json_body
        if response.status_code == 404:
            return None
        if response.status_code in {401}:
            raise GitHubAuthError("GitHub authentication failed")
        if response.status_code in {403, 429}:
            self._raise_rate_or_forbidden(response)
        raise GitHubClientError(f"Unexpected repository status {response.status_code}")

    def search_repositories_by_topics(
        self,
        topics: list[str],
        *,
        per_topic: int = 15,
        created_after: Any | None = None,
        max_stars: int | None = None,
    ) -> list[dict[str, Any]]:
        """
        Rate-limited GitHub Search for public repositories by topic.

        Used as a personal Discover candidate source — not bulk crawl.
        Deduplicates by repository id across topic queries.
        """
        self.require_token()
        per_topic = max(1, min(per_topic, 30))
        by_id: dict[str, dict[str, Any]] = {}
        for topic in topics:
            safe = "".join(ch for ch in topic.lower() if ch.isalnum() or ch in {"-", "_", "."})
            if not safe:
                continue
            q_parts = [f"topic:{safe}", "is:public"]
            if created_after is not None:
                q_parts.append(f"created:>{created_after.isoformat()}")
            if max_stars is not None:
                q_parts.append(f"stars:<{int(max_stars)}")
            query = urlencode(
                {
                    "q": " ".join(q_parts),
                    "sort": "updated",
                    "order": "desc",
                    "per_page": str(per_topic),
                }
            )
            url = f"https://api.github.com/search/repositories?{query}"
            response = self._request("GET", url)
            body = response.json_body
            items = body.get("items") if isinstance(body, dict) else None
            if not isinstance(items, list):
                continue
            for repo in items:
                if not isinstance(repo, dict) or repo.get("id") is None:
                    continue
                repo_id = str(repo["id"])
                if repo_id in by_id:
                    continue
                topics_raw = repo.get("topics") or []
                if not isinstance(topics_raw, list):
                    topics_raw = []
                owner = repo.get("owner") if isinstance(repo.get("owner"), dict) else {}
                by_id[repo_id] = {
                    "id": repo["id"],
                    "full_name": repo.get("full_name"),
                    "html_url": repo.get("html_url"),
                    "description": repo.get("description"),
                    "language": repo.get("language"),
                    "topics": [str(t).lower() for t in topics_raw if t is not None],
                    "stargazers_count": repo.get("stargazers_count"),
                    "private": bool(repo.get("private")),
                    "created_at": repo.get("created_at"),
                    "owner": {
                        "login": owner.get("login"),
                        "type": owner.get("type"),
                    },
                }
        return list(by_id.values())

    def _request(
        self,
        method: str,
        url: str,
        *,
        accept: str = "application/vnd.github+json",
    ) -> HttpResponse:
        response = self._request_raw(method, url, accept=accept)
        if response.status_code == 401:
            raise GitHubAuthError("GitHub authentication failed")
        if response.status_code in {403, 429}:
            self._raise_rate_or_forbidden(response)
        if response.status_code >= 500:
            raise GitHubClientError(f"GitHub 5xx: {response.status_code}")
        if response.status_code >= 400:
            raise GitHubClientError(f"GitHub error {response.status_code}")
        return response

    def _request_raw(
        self,
        method: str,
        url: str,
        *,
        accept: str = "application/vnd.github+json",
    ) -> HttpResponse:
        headers = self._headers(accept=accept)
        last_error: Exception | None = None
        for attempt in range(MAX_PAGE_RETRIES):
            try:
                response = self.transport.request(method, url, headers=headers)
            except GitHubClientError:
                raise
            except Exception as exc:  # network
                last_error = exc
                self.clock.sleep(0.5 * (2**attempt))
                continue
            if response.status_code in {403, 429} and self._is_rate_limited(response):
                wait = self._retry_after_seconds(response)
                if attempt + 1 >= MAX_PAGE_RETRIES:
                    raise GitHubRateLimitError(
                        "GitHub rate limit exceeded",
                        retry_after=wait,
                    )
                self.clock.sleep(wait)
                continue
            if response.status_code >= 500:
                if attempt + 1 >= MAX_PAGE_RETRIES:
                    raise GitHubClientError(f"GitHub 5xx after retries: {response.status_code}")
                self.clock.sleep(0.5 * (2**attempt))
                continue
            return response
        raise GitHubClientError(f"GitHub request failed: {last_error}")

    def _is_rate_limited(self, response: HttpResponse) -> bool:
        if response.status_code == 429:
            return True
        remaining = response.headers.get("x-ratelimit-remaining")
        if remaining == "0":
            return True
        message = ""
        if isinstance(response.json_body, dict):
            message = str(response.json_body.get("message", "")).lower()
        return "rate limit" in message

    def _retry_after_seconds(self, response: HttpResponse) -> float:
        retry_after = response.headers.get("retry-after")
        waits: list[float] = []
        if retry_after:
            try:
                waits.append(float(retry_after))
            except ValueError:
                pass
        reset = response.headers.get("x-ratelimit-reset")
        if reset:
            try:
                reset_at = datetime.fromtimestamp(int(reset), tz=self.clock.now().tzinfo)
                waits.append(max(0.0, (reset_at - self.clock.now()).total_seconds()))
            except ValueError:
                pass
        if not waits:
            return 60.0
        return max(waits)

    def _raise_rate_or_forbidden(self, response: HttpResponse) -> None:
        if self._is_rate_limited(response):
            raise GitHubRateLimitError(
                "GitHub rate limit exceeded",
                retry_after=self._retry_after_seconds(response),
            )
        raise GitHubForbiddenError("GitHub permission denied")


# Re-export for package convenience
__all__ = ["AccountPreview", "GitHubClient", "ParsedStar"]
