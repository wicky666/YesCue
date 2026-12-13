"""HTTP(S) URL normalization without network I/O."""

from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote, unquote, urlparse, urlunparse

from unilike.domain_errors import InvalidArgument

_DEFAULT_PORTS = {"http": 80, "https": 443}
_SENSITIVE_QUERY_KEYS = {
    "token",
    "access_token",
    "refresh_token",
    "id_token",
    "api_key",
    "apikey",
    "key",
    "password",
    "secret",
    "signature",
    "sig",
    "auth",
}


@dataclass(frozen=True, slots=True)
class NormalizedUrl:
    original: str
    normalized: str
    scheme: str
    host: str
    path: str
    query: str
    fragment: str


def normalize_http_url(raw: str) -> NormalizedUrl:
    if raw is None or not str(raw).strip():
        raise InvalidArgument("URL is required")
    text = str(raw).strip()
    parsed = urlparse(text)
    scheme = (parsed.scheme or "").lower()
    if scheme not in {"http", "https"}:
        raise InvalidArgument("Only http and https URLs are allowed")
    if parsed.username or parsed.password:
        raise InvalidArgument("URLs must not embed credentials")
    host = (parsed.hostname or "").lower()
    if not host:
        raise InvalidArgument("URL host is required")
    port = parsed.port
    default_port = _DEFAULT_PORTS[scheme]
    netloc = host
    if port is not None and port != default_port:
        netloc = f"{host}:{port}"

    # Preserve path case and trailing slash; decode once then re-quote safely.
    path = quote(unquote(parsed.path or ""), safe="/:@-._~!$&'()*+,;=")
    query = parsed.query or ""
    if query:
        _reject_sensitive_query(query)
    fragment = parsed.fragment or ""

    normalized = urlunparse((scheme, netloc, path, "", query, fragment))
    return NormalizedUrl(
        original=text,
        normalized=normalized,
        scheme=scheme,
        host=host,
        path=path,
        query=query,
        fragment=fragment,
    )


def _reject_sensitive_query(query: str) -> None:
    for part in query.split("&"):
        if not part:
            continue
        key = part.split("=", 1)[0].lower()
        if key in _SENSITIVE_QUERY_KEYS:
            raise InvalidArgument("URL query contains sensitive parameters")


def is_github_repository_root(url: NormalizedUrl) -> bool:
    if url.host not in {"github.com", "www.github.com"}:
        return False
    parts = [p for p in url.path.split("/") if p]
    if len(parts) != 2:
        return False
    if url.query or url.fragment:
        return False
    return True
