"""P1-03 GitHub Star import — fixture-driven acceptance."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pytest

from unilike.domain_errors import Busy
from unilike.github.client import GitHubClient
from unilike.github.clock import FakeClock
from unilike.github.errors import (
    GitHubForbiddenError,
    GitHubRateLimitError,
    GitHubRedirectError,
    MissingCredentialError,
)
from unilike.github.import_service import StarImportService
from unilike.github.parse import parse_starred_page
from unilike.github.transport import FixtureTransport, HttpResponse
from unilike.db.models import Endorsement
from sqlalchemy import select

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "github"


def _load(name: str):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def _star_client(transport: FixtureTransport, **kwargs) -> GitHubClient:
    return GitHubClient(token="test-token", transport=transport, **kwargs)


def test_missing_credential_preview() -> None:
    client = GitHubClient(token="")
    with pytest.raises(MissingCredentialError):
        client.preview_account()


def test_reject_cross_host_next_and_redirect() -> None:
    transport = FixtureTransport()
    with pytest.raises(GitHubRedirectError):
        transport.request("GET", "https://evil.example/user", headers={})

    transport.add(
        "https://api.github.com/user/starred?per_page=100&sort=created&direction=asc",
        HttpResponse(
            200,
            {"link": '<https://evil.example/user/starred?page=2>; rel="next"'},
            _load("starred_page1.json"),
            "https://api.github.com/user/starred",
        ),
    )
    client = _star_client(transport)
    with pytest.raises(GitHubRedirectError):
        list(client.iter_starred_pages(per_page=100))



def test_parse_two_pages_whitelist_and_times() -> None:
    page1 = parse_starred_page(_load("starred_page1.json"))
    page2 = parse_starred_page(_load("starred_page2.json"))
    assert len(page1) == 4  # includes duplicate id 11 and private
    public = [s for s in page1 if s.skipped_reason is None]
    skipped_private = [s for s in page1 if s.skipped_reason == "private_repository"]
    assert len(skipped_private) == 1
    alpha = next(s for s in public if s.repo_id == "11")
    assert alpha.metadata["topics"] == ["mcp", "agent"] or alpha.metadata["topics"] == [
        "mcp"
    ]
    # duplicate entry without starred_at must not invent a timestamp
    dup = [s for s in page1 if s.repo_id == "11"]
    assert any(s.starred_at is None for s in dup)
    assert any(isinstance(s.starred_at, datetime) for s in dup)

    missing_time = next(s for s in page2 if s.repo_id == "15")
    assert missing_time.starred_at is None
    renamed = next(s for s in page2 if s.repo_id == "14")
    assert renamed.full_name == "acme/gamma-renamed"


def test_import_two_pages_mutex_cancel_and_counts(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    owner_id = str(ctx.owner_id)
    transport = FixtureTransport()
    transport.add(
        "https://api.github.com/user",
        HttpResponse(200, {"x-oauth-scopes": ""}, _load("user.json"), "https://api.github.com/user"),
    )
    page1_url = "https://api.github.com/user/starred?per_page=2&sort=created&direction=asc"
    page2_url = "https://api.github.com/user/starred?per_page=2&page=2&sort=created&direction=asc"
    transport.add(
        page1_url,
        HttpResponse(
            200,
            {"link": f'<{page2_url}>; rel="next"'},
            _load("starred_page1.json"),
            page1_url,
        ),
    )
    transport.add(
        page2_url,
        HttpResponse(200, {}, _load("starred_page2.json"), page2_url),
    )
    # reconcile lookups for ids not needed if all still present — add stubs anyway
    for repo_id in ("11", "12", "14", "15"):
        transport.add(
            f"https://api.github.com/repositories/{repo_id}",
            HttpResponse(
                200,
                {},
                {
                    "id": int(repo_id),
                    "private": False,
                    "name": f"r{repo_id}",
                    "owner": {"login": "acme"},
                },
                f"https://api.github.com/repositories/{repo_id}",
            ),
        )
        transport.add(
            f"https://api.github.com/user/starred/acme/r{repo_id}",
            HttpResponse(204, {}, None, f"https://api.github.com/user/starred/acme/r{repo_id}"),
        )

    client = _star_client(transport)
    svc = StarImportService(db_session, client)
    run = svc.start(owner_id=owner_id)
    with pytest.raises(Busy):
        svc.start(owner_id=owner_id, force_interrupt_stale=False)

    finished = svc.run(run.id, owner_id=owner_id, per_page=2, reconcile=True)
    assert finished.status == "succeeded"
    assert finished.page == 2
    counts = finished.counts
    assert counts["skipped"] >= 1
    assert counts["created"] >= 4
    natives = list(
        db_session.scalars(
            select(Endorsement).where(
                Endorsement.owner_id == owner_id,
                Endorsement.source_type == "native_star",
            )
        )
    )
    assert all(len(e.values) == 0 for e in natives)
    assert all(e.reason is None for e in natives)

    # Cancel mid-flight on a fresh run
    transport2 = FixtureTransport()
    transport2.add(
        "https://api.github.com/user",
        HttpResponse(200, {}, _load("user.json"), "https://api.github.com/user"),
    )
    slow_url = "https://api.github.com/user/starred?per_page=100&sort=created&direction=asc"
    transport2.add(
        slow_url,
        HttpResponse(200, {}, _load("starred_page1.json"), slow_url),
    )
    client2 = _star_client(transport2)
    svc2 = StarImportService(db_session, client2)
    # interrupt previous active if any
    run2 = svc2.start(owner_id=owner_id, force_interrupt_stale=True)
    svc2.cancel(run2.id, owner_id=owner_id)
    cancelled = svc2.run(run2.id, owner_id=owner_id)
    assert cancelled.status == "cancelled"


def test_rate_limit_uses_retry_after_and_permission_fails(
    db_session, owner_web_context
) -> None:
    clock = FakeClock()
    transport = FixtureTransport()
    transport.add(
        "https://api.github.com/user",
        HttpResponse(
            403,
            {
                "x-ratelimit-remaining": "0",
                "x-ratelimit-reset": str(int(clock.now().timestamp()) + 30),
                "retry-after": "10",
            },
            {"message": "API rate limit exceeded"},
            "https://api.github.com/user",
        ),
    )
    client = _star_client(transport, clock=clock)
    with pytest.raises(GitHubRateLimitError):
        client.preview_account()
    assert clock.slept
    assert max(clock.slept) >= 10

    transport2 = FixtureTransport()
    transport2.add(
        "https://api.github.com/user",
        HttpResponse(
            403,
            {"x-ratelimit-remaining": "10"},
            {"message": "Resource not accessible by personal access token"},
            "https://api.github.com/user",
        ),
    )
    client2 = _star_client(transport2)
    with pytest.raises(GitHubForbiddenError):
        client2.preview_account()


def test_reconcile_revokes_only_confirmed_missing(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    owner_id = str(ctx.owner_id)
    transport = FixtureTransport()
    transport.add(
        "https://api.github.com/user",
        HttpResponse(200, {}, _load("user.json"), "https://api.github.com/user"),
    )
    # First import creates repo 11 and 12
    url = "https://api.github.com/user/starred?per_page=100&sort=created&direction=asc"
    transport.add(
        url,
        HttpResponse(
            200,
            {},
            [
                {
                    "starred_at": "2024-01-01T00:00:00Z",
                    "repo": {
                        "id": 11,
                        "full_name": "acme/alpha",
                        "html_url": "https://github.com/acme/alpha",
                        "private": False,
                        "name": "alpha",
                        "owner": {"login": "acme"},
                        "topics": [],
                    },
                },
                {
                    "starred_at": "2024-01-02T00:00:00Z",
                    "repo": {
                        "id": 12,
                        "full_name": "acme/beta",
                        "html_url": "https://github.com/acme/beta",
                        "private": False,
                        "name": "beta",
                        "owner": {"login": "acme"},
                        "topics": [],
                    },
                },
            ],
            url,
        ),
    )
    client = _star_client(transport)
    svc = StarImportService(db_session, client)
    run = svc.start(owner_id=owner_id)
    svc.run(run.id, owner_id=owner_id, reconcile=False)
    db_session.commit()

    # Second import: only repo 11 remains; 12 is publicly visible but unstarred
    transport2 = FixtureTransport()
    transport2.add(
        "https://api.github.com/user",
        HttpResponse(200, {}, _load("user.json"), "https://api.github.com/user"),
    )
    transport2.add(
        url,
        HttpResponse(
            200,
            {},
            [
                {
                    "starred_at": "2024-01-01T00:00:00Z",
                    "repo": {
                        "id": 11,
                        "full_name": "acme/alpha",
                        "html_url": "https://github.com/acme/alpha",
                        "private": False,
                        "name": "alpha",
                        "owner": {"login": "acme"},
                        "topics": [],
                    },
                }
            ],
            url,
        ),
    )
    transport2.add(
        "https://api.github.com/repositories/12",
        HttpResponse(
            200,
            {},
            {
                "id": 12,
                "private": False,
                "name": "beta",
                "owner": {"login": "acme"},
            },
            "https://api.github.com/repositories/12",
        ),
    )
    transport2.add(
        "https://api.github.com/user/starred/acme/beta",
        HttpResponse(404, {}, {"message": "Not Found"}, "https://api.github.com/user/starred/acme/beta"),
    )
    # Ambiguous: repo 99 gone entirely should not revoke if we had it — add via first? skip
    client2 = _star_client(transport2)
    svc2 = StarImportService(db_session, client2)
    run2 = svc2.start(owner_id=owner_id, force_interrupt_stale=True)
    finished = svc2.run(run2.id, owner_id=owner_id, reconcile=True)
    assert finished.status == "succeeded"
    assert finished.counts["revoked"] == 1
    rows = list(
        db_session.scalars(
            select(Endorsement).where(
                Endorsement.owner_id == owner_id,
                Endorsement.source_type == "native_star",
            )
        )
    )
    by_status = {r.status for r in rows}
    assert "revoked" in by_status
    assert "active" in by_status


def test_switched_user_refused(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    owner_id = str(ctx.owner_id)
    transport = FixtureTransport()
    transport.add(
        "https://api.github.com/user",
        HttpResponse(200, {}, _load("user.json"), "https://api.github.com/user"),
    )
    url = "https://api.github.com/user/starred?per_page=100&sort=created&direction=asc"
    transport.add(url, HttpResponse(200, {}, [], url))
    client = _star_client(transport)
    svc = StarImportService(db_session, client)
    run = svc.start(owner_id=owner_id)
    svc.run(run.id, owner_id=owner_id, reconcile=False)
    db_session.commit()

    transport2 = FixtureTransport()
    other = dict(_load("user.json"))
    other["id"] = 9999
    transport2.add(
        "https://api.github.com/user",
        HttpResponse(200, {}, other, "https://api.github.com/user"),
    )
    client2 = _star_client(transport2)
    svc2 = StarImportService(db_session, client2)
    run2 = svc2.start(owner_id=owner_id, force_interrupt_stale=True)
    finished = svc2.run(run2.id, owner_id=owner_id)
    assert finished.status == "failed"
    assert finished.error_code in {"UNAUTHENTICATED", "GITHUB_ERROR"}


def test_5xx_retries_then_fails() -> None:
    clock = FakeClock()
    transport = FixtureTransport()
    transport.add(
        "https://api.github.com/user",
        HttpResponse(503, {}, {"message": "unavailable"}, "https://api.github.com/user"),
    )
    client = _star_client(transport, clock=clock)
    with pytest.raises(Exception):
        client.preview_account()
    assert len(clock.slept) >= 2


def test_real_import_blocked_without_token() -> None:
    """P1-03.06 requires Founder-configured UNILIKE_GITHUB_TOKEN."""
    client = GitHubClient(token="")
    with pytest.raises(MissingCredentialError):
        client.require_token()
