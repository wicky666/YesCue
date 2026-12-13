"""Parse GitHub starring responses (application/vnd.github.star+json)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

from unilike.domain_errors import InvalidArgument
from unilike.timeutil import ensure_utc

METADATA_WHITELIST = frozenset(
    {
        "full_name",
        "html_url",
        "description",
        "topics",
        "language",
        "license",
        "stargazers_count",
        "private",
        "name",
        "owner_login",
    }
)

API_HOST = "api.github.com"


@dataclass(frozen=True, slots=True)
class ParsedStar:
    repo_id: str
    full_name: str
    html_url: str
    starred_at: datetime | None
    private: bool
    metadata: dict[str, Any]
    skipped_reason: str | None = None


def parse_starred_at(raw: Any) -> datetime | None:
    """Parse starred_at; missing or invalid yields None (never invent now)."""
    if raw is None or raw == "":
        return None
    if not isinstance(raw, str):
        return None
    text = raw.replace("Z", "+00:00")
    try:
        return ensure_utc(datetime.fromisoformat(text))
    except ValueError:
        return None


def extract_repo_metadata(repo: dict[str, Any]) -> dict[str, Any]:
    license_info = repo.get("license")
    license_spdx = None
    if isinstance(license_info, dict):
        license_spdx = license_info.get("spdx_id") or license_info.get("key")
    owner = repo.get("owner") if isinstance(repo.get("owner"), dict) else {}
    topics = repo.get("topics")
    if topics is None:
        topics = []
    if not isinstance(topics, list):
        topics = []
    payload = {
        "full_name": repo.get("full_name"),
        "html_url": repo.get("html_url"),
        "description": repo.get("description"),
        "topics": [str(t).lower() for t in topics if t is not None],
        "language": repo.get("language"),
        "license": license_spdx,
        "stargazers_count": repo.get("stargazers_count"),
        "private": bool(repo.get("private")),
        "name": repo.get("name"),
        "owner_login": owner.get("login"),
    }
    return {k: v for k, v in payload.items() if k in METADATA_WHITELIST}


def parse_star_item(item: Any) -> ParsedStar | None:
    if not isinstance(item, dict):
        return None
    # star+json wraps repository under "repo" with top-level starred_at.
    if "repo" in item:
        repo = item.get("repo")
        starred_at = parse_starred_at(item.get("starred_at"))
    else:
        repo = item
        starred_at = parse_starred_at(item.get("starred_at"))
    if not isinstance(repo, dict):
        return None
    repo_id = repo.get("id")
    if repo_id is None:
        return None
    full_name = repo.get("full_name") or ""
    html_url = repo.get("html_url") or ""
    private = bool(repo.get("private"))
    meta = extract_repo_metadata(repo)
    if private:
        return ParsedStar(
            repo_id=str(repo_id),
            full_name=full_name,
            html_url=html_url,
            starred_at=starred_at,
            private=True,
            metadata=meta,
            skipped_reason="private_repository",
        )
    if not full_name or not html_url:
        return ParsedStar(
            repo_id=str(repo_id),
            full_name=full_name,
            html_url=html_url,
            starred_at=starred_at,
            private=False,
            metadata=meta,
            skipped_reason="incomplete_fields",
        )
    return ParsedStar(
        repo_id=str(repo_id),
        full_name=str(full_name),
        html_url=str(html_url),
        starred_at=starred_at,
        private=False,
        metadata=meta,
        skipped_reason=None,
    )


def parse_starred_page(payload: Any) -> list[ParsedStar]:
    if not isinstance(payload, list):
        raise InvalidArgument("Starred page must be a JSON array")
    results: list[ParsedStar] = []
    for item in payload:
        parsed = parse_star_item(item)
        if parsed is not None:
            results.append(parsed)
    return results


def parse_link_next(link_header: str | None) -> str | None:
    """Return next URL from GitHub Link header, or None."""
    if not link_header:
        return None
    for part in link_header.split(","):
        section = part.strip()
        if 'rel="next"' not in section:
            continue
        if section.startswith("<") and ">" in section:
            return section[1 : section.index(">")]
    return None
