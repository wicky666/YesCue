"""One policy and one set of defaults for local Web and MCP discovery."""
from sqlalchemy import select

from yescue.db.models import DiscoveryFeedback
from yescue.discovery.collaborative_service import CollaborativeDiscoverService
from yescue.discovery.filters import DiscoverQuery
from yescue.discovery.service import DiscoverService
from yescue.domain_errors import InvalidArgument


def discover(session, ctx, *, mode="auto", limit=10, min_similarity=0.05,
             created_within_days=30, max_stars=500, min_score=0.05, prefer_indie=False,
             commercial_research=False, client_factory=None):
    if mode not in {"auto","personal","collaborative"}:
        raise InvalidArgument("Invalid discovery mode")
    excluded = set(session.scalars(select(DiscoveryFeedback.github_repo_id)
                                  .where(DiscoveryFeedback.owner_id == str(ctx.owner_id))))
    # Trial corpora never silently replace the owner's personal search.
    if mode == "collaborative":
        result = CollaborativeDiscoverService(session).discover(ctx,limit=limit,
                                                               min_similarity=min_similarity)
        result.update(mode=mode, source_kind="peer_interest",
                      effective_filters=dict(limit=limit,min_similarity=min_similarity),
                      ignored_filters=["created_within_days","max_stars","prefer_indie",
                                       "commercial_research","min_score"])
        result["items"] = [i for i in result["items"] if i["github_repo_id"] not in excluded]
        return result
    q = DiscoverQuery(limit=limit, created_within_days=created_within_days, max_stars=max_stars,
                      min_score=min_score,prefer_indie=prefer_indie,
                      commercial_research=commercial_research).normalized()
    client = client_factory() if client_factory else None
    try:
        service = DiscoverService(session,github=client)
        result = service.to_dict(service.discover(ctx,q,excluded=excluded))
    finally:
        if client is not None:
            client.close()
    result.update(mode="personal",source_kind="github_search",
                  effective_filters=result["query"],ignored_filters=["min_similarity"])
    return result
