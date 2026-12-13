"""Collaborative Discover using authorized peer corpora."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from unilike.discovery.known import build_known_set
from unilike.discovery.peers import PeerService
from unilike.graph.collaborative import collaborative_recommend
from unilike.identity.context import AccessContext
from unilike.timeutil import utcnow

ALGORITHM_VERSION = "discover-collaborative-v1"
DATA_SCOPE = "authorized_peers"


class CollaborativeDiscoverService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.peers = PeerService(session)

    def discover(
        self,
        ctx: AccessContext,
        *,
        limit: int = 10,
        min_similarity: float = 0.05,
    ) -> dict[str, Any]:
        limit = max(1, min(limit, 30))
        min_similarity = max(0.0, min(min_similarity, 1.0))
        as_of = utcnow().isoformat()
        known = build_known_set(self.session, ctx)
        mine = set(known.github_repo_ids)
        peer_sets = self.peers.load_peer_sets(ctx)

        if not peer_sets:
            return {
                "status": "insufficient_peers",
                "algorithm_version": ALGORITHM_VERSION,
                "data_scope": DATA_SCOPE,
                "as_of": as_of,
                "known_count": len(mine),
                "peer_count": 0,
                "similar_peers": [],
                "items": [],
                "message": (
                    "Collaborative discovery needs authorized peer corpora. "
                    "Add consented peer star sets via POST /v1/discovery/peers."
                ),
            }

        if not mine:
            return {
                "status": "insufficient_profile",
                "algorithm_version": ALGORITHM_VERSION,
                "data_scope": DATA_SCOPE,
                "as_of": as_of,
                "known_count": 0,
                "peer_count": len(peer_sets),
                "similar_peers": [],
                "items": [],
                "message": "Import your Stars or endorsements before collaborative discovery.",
            }

        similar, items = collaborative_recommend(
            mine,
            peer_sets,
            min_similarity=min_similarity,
            limit=limit,
        )
        if not similar:
            return {
                "status": "insufficient_overlap",
                "algorithm_version": ALGORITHM_VERSION,
                "data_scope": DATA_SCOPE,
                "as_of": as_of,
                "known_count": len(mine),
                "peer_count": len(peer_sets),
                "similar_peers": [],
                "items": [],
                "message": "No peer overlapped your known set above the similarity threshold.",
            }
        if not items:
            return {
                "status": "insufficient_candidates",
                "algorithm_version": ALGORITHM_VERSION,
                "data_scope": DATA_SCOPE,
                "as_of": as_of,
                "known_count": len(mine),
                "peer_count": len(peer_sets),
                "similar_peers": [
                    {
                        "peer_key": row.peer_key,
                        "label": row.label,
                        "jaccard": row.jaccard,
                        "cosine": row.cosine,
                        "overlap": row.overlap,
                    }
                    for row in similar
                ],
                "items": [],
                "message": "Similar peers found, but no unseen projects remain to recommend.",
            }

        return {
            "status": "ok",
            "algorithm_version": ALGORITHM_VERSION,
            "data_scope": DATA_SCOPE,
            "as_of": as_of,
            "known_count": len(mine),
            "peer_count": len(peer_sets),
            "similar_peers": [
                {
                    "peer_key": row.peer_key,
                    "label": row.label,
                    "jaccard": row.jaccard,
                    "cosine": row.cosine,
                    "overlap": row.overlap,
                }
                for row in similar
            ],
            "items": [
                {
                    "github_repo_id": item.object_id,
                    "full_name": item.full_name,
                    "url": item.html_url
                    or (
                        f"https://github.com/{item.full_name}" if item.full_name else None
                    ),
                    "title": item.full_name,
                    "score": item.score,
                    "support_count": item.support_count,
                    "supporter_peer_keys": list(item.supporter_peer_keys),
                    "data_scope": DATA_SCOPE,
                    "reason_codes": ["collaborative_jaccard", "authorized_peers"],
                    "explanation": (
                        f"Recommended because {item.support_count} similar peer(s) "
                        f"({', '.join(item.supporter_peer_keys)}) hold it and you do not. "
                        f"Weighted Jaccard support={item.score}. No LLM involved."
                    ),
                    "suggested_dimensions": ["worth_studying"],
                }
                for item in items
            ],
        }
