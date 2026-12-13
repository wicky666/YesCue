"""Personal Discover scoring, filters, and known-set exclusion."""

from __future__ import annotations

from datetime import date
from yescue.discovery.filters import DiscoverQuery, is_indie_candidate
from yescue.discovery.known import build_known_set
from yescue.discovery.score import jaccard, score_candidate
from yescue.discovery.service import DiscoverService
from yescue.endorsements import EndorsementService
from yescue.objects import ObjectService
from yescue.timeutil import utcnow


def test_jaccard_and_score_deterministic() -> None:
    assert jaccard({"a", "b"}, {"b", "c"}) == 1 / 3
    assert jaccard(set(), set()) == 0.0
    first = score_candidate(
        profile_topics={"mcp", "agents"},
        profile_languages={"Python"},
        candidate_topics={"mcp", "rust"},
        candidate_language="Python",
    )
    second = score_candidate(
        profile_topics={"mcp", "agents"},
        profile_languages={"Python"},
        candidate_topics={"mcp", "rust"},
        candidate_language="Python",
    )
    assert first == second
    assert first.matched_topics == ("mcp",)


def test_indie_heuristic() -> None:
    assert is_indie_candidate({"owner": {"login": "alice", "type": "User"}})
    assert not is_indie_candidate({"owner": {"login": "microsoft", "type": "Organization"}})


def test_discover_filters_known_stars_and_indie(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    objects = ObjectService(db_session)
    endorsements = EndorsementService(db_session)

    known_repo = objects.upsert_github_repository(
        repo_id=101,
        full_name="acme/known",
        html_url="https://github.com/acme/known",
        metadata={
            "full_name": "acme/known",
            "topics": ["mcp", "agents"],
            "language": "Python",
            "description": "known",
        },
        observed_at=utcnow(),
    )
    endorsements._upsert_row(  # noqa: SLF001
        owner_id=str(ctx.owner_id),
        actor_id=str(ctx.owner_id),
        writer_id=str(ctx.owner_id),
        object_id=known_repo.id,
        source_type="native_star",
        dimensions=[],
        reason=None,
        expected_version=0,
        allow_empty_dimensions=True,
    )
    db_session.commit()

    known = build_known_set(db_session, ctx)
    assert "101" in known.github_repo_ids

    def fake_fetch(topics: list[str], query: DiscoverQuery):
        assert query.max_stars == 500
        assert query.created_within_days == 30
        assert "mcp" in topics or "agents" in topics
        return [
            {
                "id": 101,
                "full_name": "acme/known",
                "html_url": "https://github.com/acme/known",
                "description": "filtered",
                "language": "Python",
                "topics": ["mcp"],
                "stargazers_count": 10,
                "private": False, "created_at": date.today().isoformat(),
                "owner": {"login": "acme", "type": "User"},
            },
            {
                "id": 201,
                "full_name": "indie/better-mcp",
                "html_url": "https://github.com/indie/better-mcp",
                "description": "unseen early",
                "language": "Python",
                "topics": ["mcp", "agents"],
                "stargazers_count": 42,
                "private": False, "created_at": date.today().isoformat(),
                "owner": {"login": "indie", "type": "User"},
            },
            {
                "id": 301,
                "full_name": "microsoft/huge",
                "html_url": "https://github.com/microsoft/huge",
                "description": "mega",
                "language": "Python",
                "topics": ["mcp"],
                "stargazers_count": 100,
                "private": False, "created_at": date.today().isoformat(),
                "owner": {"login": "microsoft", "type": "Organization"},
            },
            {
                "id": 401,
                "full_name": "indie/too-popular",
                "html_url": "https://github.com/indie/too-popular",
                "description": "over star cap",
                "language": "Python",
                "topics": ["mcp"],
                "stargazers_count": 900,
                "private": False, "created_at": date.today().isoformat(),
                "owner": {"login": "indie2", "type": "User"},
            },
        ]

    service = DiscoverService(db_session, candidate_fetcher=fake_fetch)
    result = service.discover(
        ctx,
        DiscoverQuery(
            limit=10,
            created_within_days=30,
            max_stars=500,
            prefer_indie=True,
            commercial_research=True,
        ),
    )
    assert result.status == "ok"
    assert result.algorithm_version == "discover-personal-v2"
    assert [item["full_name"] for item in result.items] == ["indie/better-mcp"]
    assert "indie_heuristic" in result.items[0]["reason_codes"]
    assert "commercial_potential" not in result.items[0]["suggested_dimensions"]
    assert any(u["capability"] == "find_similar_users" for u in (result.unavailable or []))


def test_discover_insufficient_profile(db_session, owner_web_context) -> None:
    ctx, _ = owner_web_context
    service = DiscoverService(db_session, candidate_fetcher=lambda *_: [])
    result = service.discover(ctx)
    assert result.status == "insufficient_profile"
    assert result.items == []
