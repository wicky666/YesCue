"""Discover query filters for agent-facing product queries."""

from __future__ import annotations

from dataclasses import dataclass

# Owners that are rarely "independent developer" signals for early products.
MEGA_ORG_LOGINS = frozenset(
    {
        "microsoft",
        "google",
        "googlesource",
        "facebook",
        "meta",
        "amazon",
        "aws",
        "apple",
        "ibm",
        "oracle",
        "alibaba",
        "tencent",
        "baidu",
        "bytedance",
        "huggingface",
        "nvidia",
        "intel",
        "redhat",
        "hashicorp",
        "github",
        "gitlab",
        "apache",
        "cncf",
        "kubernetes",
        "docker",
        "elastic",
        "mongodb",
        "redis",
        "vercel",
        "netlify",
        "cloudflare",
        "openai",
        "anthropics",
        "anthropic",
    }
)


@dataclass(frozen=True)
class DiscoverQuery:
    limit: int = 10
    topic_limit: int = 3
    created_within_days: int | None = None
    max_stars: int | None = None
    min_score: float = 0.05
    prefer_indie: bool = False
    commercial_research: bool = False

    def normalized(self) -> DiscoverQuery:
        limit = max(1, min(self.limit, 30))
        topic_limit = max(1, min(self.topic_limit, 5))
        days = self.created_within_days
        if days is not None:
            days = max(1, min(days, 365))
        max_stars = self.max_stars
        if max_stars is not None:
            max_stars = max(1, min(max_stars, 100_000))
        min_score = max(0.0, min(self.min_score, 1.0))
        return DiscoverQuery(
            limit=limit,
            topic_limit=topic_limit,
            created_within_days=days,
            max_stars=max_stars,
            min_score=min_score,
            prefer_indie=self.prefer_indie,
            commercial_research=self.commercial_research,
        )


def is_indie_candidate(repo: dict) -> bool:
    owner = repo.get("owner") if isinstance(repo.get("owner"), dict) else {}
    login = str(owner.get("login") or "").lower()
    owner_type = str(owner.get("type") or "")
    if login in MEGA_ORG_LOGINS:
        return False
    if owner_type and owner_type != "User":
        # Organizations can still be indie teams; soft-exclude only mega list above.
        return login not in MEGA_ORG_LOGINS
    return True
