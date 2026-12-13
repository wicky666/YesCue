"""HTTP transport abstraction for live GitHub and fixtures."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlparse

import httpx

from unilike.github.errors import GitHubRedirectError
from unilike.github.parse import API_HOST


@dataclass(frozen=True)
class HttpResponse:
    status_code: int
    headers: dict[str, str]
    json_body: Any
    url: str


class Transport(Protocol):
    def request(self, method: str, url: str, *, headers: dict[str, str]) -> HttpResponse: ...


class HttpxTransport:
    """Live HTTPS transport restricted to api.github.com."""

    def __init__(self, *, timeout: float = 30.0) -> None:
        self._client = httpx.Client(
            timeout=timeout,
            follow_redirects=False,
            headers={"Accept": "application/vnd.github+json"},
        )

    def request(self, method: str, url: str, *, headers: dict[str, str]) -> HttpResponse:
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname != API_HOST:
            raise GitHubRedirectError(f"Refusing non-api.github.com URL: {url}")
        response = self._client.request(method, url, headers=headers)
        # Manual redirect check: only same-host path allowed.
        if response.is_redirect:
            location = response.headers.get("location", "")
            loc = urlparse(location)
            if loc.hostname and loc.hostname != API_HOST:
                raise GitHubRedirectError(f"Cross-host redirect blocked: {location}")
            if loc.scheme and loc.scheme != "https":
                raise GitHubRedirectError(f"Non-HTTPS redirect blocked: {location}")
            # Re-issue once to absolute same-host location.
            if location.startswith("/"):
                location = f"https://{API_HOST}{location}"
            response = self._client.request(method, location, headers=headers)
            if response.is_redirect:
                raise GitHubRedirectError("Multiple redirects are not followed")
        try:
            body: Any = response.json() if response.content else None
        except ValueError:
            body = None
        return HttpResponse(
            status_code=response.status_code,
            headers={k.lower(): v for k, v in response.headers.items()},
            json_body=body,
            url=str(response.url),
        )

    def close(self) -> None:
        self._client.close()


class FixtureTransport:
    """Map exact URLs (or path+query) to canned responses for tests."""

    def __init__(self, routes: dict[str, HttpResponse] | None = None) -> None:
        self.routes = routes or {}
        self.calls: list[tuple[str, str]] = []

    def add(self, url: str, response: HttpResponse) -> None:
        self.routes[url] = response

    def request(self, method: str, url: str, *, headers: dict[str, str]) -> HttpResponse:
        _ = headers
        self.calls.append((method, url))
        parsed = urlparse(url)
        if parsed.hostname and parsed.hostname != API_HOST:
            raise GitHubRedirectError(f"Refusing non-api.github.com URL: {url}")
        if url not in self.routes:
            # Try path-only match for convenience.
            key = f"{parsed.path}"
            for route, response in self.routes.items():
                if urlparse(route).path == parsed.path and (
                    not parsed.query or urlparse(route).query == parsed.query
                ):
                    return response
            raise KeyError(f"No fixture for {method} {url}")
        return self.routes[url]
