"""Personal Discover orchestration (agent-callable product query)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import timedelta
from typing import Any, Callable

from sqlalchemy.orm import Session

from yescue.discovery.filters import DiscoverQuery, is_indie_candidate
from yescue.discovery.known import KnownSet, build_known_set
from yescue.discovery.score import score_candidate
from yescue.github.client import GitHubClient
from yescue.github.errors import MissingCredentialError
from yescue.identity.context import AccessContext
from yescue.profile import ProfileService
from yescue.timeutil import utcnow

ALGORITHM_VERSION = "discover-personal-v2"
DATA_SCOPE = "personal_match"


@dataclass
class DiscoverResult:
    status: str
    algorithm_version: str
    data_scope: str
    as_of: str
    profile_sample_count: int
    known_count: int
    candidate_fetched: int
    query: dict[str, Any]
    items: list[dict[str, Any]]
    message: str | None = None
    unavailable: list[dict[str, str]] | None = None


CandidateFetcher = Callable[[list[str], DiscoverQuery], list[dict[str, Any]]]


class DiscoverService:
    def __init__(
        self,
        session: Session,
        *,
        github: GitHubClient | None = None,
        candidate_fetcher: CandidateFetcher | None = None,
    ) -> None:
        self.session = session
        self.github = github
        self.candidate_fetcher = candidate_fetcher

    def discover(
        self,
        ctx: AccessContext,
        query: DiscoverQuery | None = None,
        *, excluded: set[str] | None = None,
    ) -> DiscoverResult:
        q = (query or DiscoverQuery()).normalized()
        as_of = utcnow().isoformat()
        query_dict = asdict(q)

        profile = ProfileService(self.session).get_profile(ctx)
        sample_count = int(profile.get("sample_count") or 0)
        topics = [str(t["key"]).lower() for t in (profile.get("topics") or []) if t.get("key")]
        languages = {
            str(t["key"]) for t in (profile.get("languages") or []) if t.get("key")
        }
        known = build_known_set(self.session, ctx)

        unavailable = [
            {
                "capability": "find_similar_users",
                "reason": "Requires authorized multi-user sharing (P2-02).",
            },
            {
                "capability": "get_value_consensus",
                "reason": "Requires authorized group endorsements (P2-02).",
            },
            {
                "capability": "get_discoverer_rank",
                "reason": "Requires historical multi-user discovery ledger.",
            },
            {
                "capability": "get_interest_trends",
                "reason": "Requires longitudinal shared interest series.",
            },
        ]

        if sample_count == 0 or not topics:
            return DiscoverResult(
                status="insufficient_profile",
                algorithm_version=ALGORITHM_VERSION,
                data_scope=DATA_SCOPE,
                as_of=as_of,
                profile_sample_count=sample_count,
                known_count=len(known.object_ids),
                candidate_fetched=0,
                query=query_dict,
                items=[],
                message="Import Stars or endorse repositories with topics before discovery.",
                unavailable=unavailable,
            )

        seed_topics = topics[: q.topic_limit]
        try:
            raw_candidates = self._fetch_candidates(seed_topics, q)
        except MissingCredentialError:
            return DiscoverResult(
                status="missing_github_token",
                algorithm_version=ALGORITHM_VERSION,
                data_scope=DATA_SCOPE,
                as_of=as_of,
                profile_sample_count=sample_count,
                known_count=len(known.object_ids),
                candidate_fetched=0,
                query=query_dict,
                items=[],
                message="Set YESCUE_GITHUB_TOKEN on the API/MCP process to search candidates.",
                unavailable=unavailable,
            )

        items = self._rank(
            [r for r in raw_candidates if str(r.get("id")) not in (excluded or ())],
            known,
            set(topics),
            languages,
            q,
        )
        if not items:
            return DiscoverResult(
                status="insufficient_candidates",
                algorithm_version=ALGORITHM_VERSION,
                data_scope=DATA_SCOPE,
                as_of=as_of,
                profile_sample_count=sample_count,
                known_count=len(known.object_ids),
                candidate_fetched=len(raw_candidates),
                query=query_dict,
                items=[],
                message="No unseen repositories matched the filters after excluding known Stars/endorsements.",
                unavailable=unavailable,
            )

        return DiscoverResult(
            status="ok",
            algorithm_version=ALGORITHM_VERSION,
            data_scope=DATA_SCOPE,
            as_of=as_of,
            profile_sample_count=sample_count,
            known_count=len(known.object_ids),
            candidate_fetched=len(raw_candidates),
            query=query_dict,
            items=items,
            unavailable=unavailable,
        )

    def _fetch_candidates(self, topics: list[str], query: DiscoverQuery) -> list[dict[str, Any]]:
        if self.candidate_fetcher is not None:
            return self.candidate_fetcher(topics, query)
        client = self.github or GitHubClient()
        try:
            created_after = None
            if query.created_within_days:
                created_after = (utcnow() - timedelta(days=query.created_within_days)).date()
            return client.search_repositories_by_topics(
                topics,
                per_topic=20,
                created_after=created_after,
                max_stars=query.max_stars,
            )
        finally:
            if self.github is None:
                client.close()

    def _rank(
        self,
        raw: list[dict[str, Any]],
        known: KnownSet,
        profile_topics: set[str],
        profile_languages: set[str],
        query: DiscoverQuery,
    ) -> list[dict[str, Any]]:
        seen: set[str] = set()
        scored: list[tuple[float, float, str, dict[str, Any]]] = []
        for repo in raw:
            repo_id = str(repo.get("id") or "")
            full_name = str(repo.get("full_name") or "").lower()
            if not repo_id or not full_name:
                continue
            if repo_id in known.github_repo_ids or full_name in known.full_names:
                continue
            if repo_id in seen:
                continue
            if repo.get("private") is True:
                continue
            stars = repo.get("stargazers_count")
            if query.max_stars is not None and (not isinstance(stars, int) or stars >= query.max_stars):
                continue
            if query.created_within_days:
                from datetime import datetime
                try:
                    created = datetime.fromisoformat(repo.get("created_at") or "").date()
                except (ValueError, TypeError):
                    continue
                today = utcnow().date()
                if not today - timedelta(days=query.created_within_days) < created <= today:
                    continue
            if query.prefer_indie and not is_indie_candidate(repo):
                continue
            seen.add(repo_id)
            topics = {str(t).lower() for t in (repo.get("topics") or []) if t}
            language = repo.get("language")
            breakdown = score_candidate(
                profile_topics=profile_topics,
                profile_languages=profile_languages,
                candidate_topics=topics,
                candidate_language=str(language) if language else None,
            )
            score = breakdown.score
            if score < query.min_score:
                continue
            reason_codes = list(breakdown.reason_codes)
            if query.prefer_indie:
                reason_codes.append("indie_heuristic")
                score = min(1.0, score + 0.05)
            if query.commercial_research:
                reason_codes.append("commercial_research_intent")
                # Prefer early, interest-aligned, not already mega-popular.
                if isinstance(stars, int) and stars <= 200:
                    score = min(1.0, score + 0.08)
            score = round(score, 4)
            if score < query.min_score:
                continue
            owner = repo.get("owner") if isinstance(repo.get("owner"), dict) else {}
            item = {
                "github_repo_id": repo_id,
                "full_name": repo.get("full_name"),
                "url": repo.get("html_url"),
                "title": repo.get("full_name"),
                "description": repo.get("description"),
                "language": language,
                "topics": sorted(topics),
                "stargazers_count": stars,
                "owner_login": owner.get("login"),
                "owner_type": owner.get("type"),
                "created_at": repo.get("created_at"),
                "score": score,
                "matched_topics": list(breakdown.matched_topics),
                "reason_codes": reason_codes,
                "data_scope": DATA_SCOPE,
                "suggested_dimensions": ["worth_studying"],
                "explanation": self._explain(
                    breakdown.matched_topics,
                    tuple(reason_codes),
                    commercial=query.commercial_research,
                ),
            }
            # Higher score first; then lower stars (earlier niche); then name.
            star_key = float(stars) if isinstance(stars, int) else 10_000.0
            scored.append((-score, star_key, full_name, item))

        scored.sort(key=lambda row: (row[0], row[1], row[2]))
        return [row[3] for row in scored[: query.limit]]

    @staticmethod
    def _explain(
        matched_topics: tuple[str, ...],
        reason_codes: tuple[str, ...],
        *,
        commercial: bool,
    ) -> str:
        parts: list[str] = []
        if matched_topics:
            parts.append(f"Interest match on topics: {', '.join(matched_topics[:6])}.")
        elif "language_match" in reason_codes:
            parts.append("Language overlaps your profile.")
        else:
            parts.append("Weak metadata match only.")
        if "indie_heuristic" in reason_codes:
            parts.append("Filtered toward non-mega-org owners (heuristic, not peer proof).")
        if commercial:
            parts.append("Flagged for commercial research follow-up (not market validation).")
        parts.append("data_scope=personal_match — not crowd consensus.")
        return " ".join(parts)

    def to_dict(self, result: DiscoverResult) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "status": result.status,
            "algorithm_version": result.algorithm_version,
            "data_scope": result.data_scope,
            "as_of": result.as_of,
            "profile_sample_count": result.profile_sample_count,
            "known_count": result.known_count,
            "candidate_fetched": result.candidate_fetched,
            "query": result.query,
            "items": result.items,
            "unavailable": result.unavailable or [],
        }
        if result.message:
            payload["message"] = result.message
        return payload
