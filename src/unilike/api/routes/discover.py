"""Discover routes: personal match and collaborative filtering."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from unilike.api.deps import get_db, web_context
from unilike.discovery import DiscoverQuery, DiscoverService
from unilike.discovery.collaborative_service import CollaborativeDiscoverService
from unilike.discovery.peers import PeerService
from unilike.identity.context import AccessContext

router = APIRouter(tags=["discover"])


@router.get("/discover")
def get_discover(
    ctx: AccessContext = Depends(web_context),
    db: Session = Depends(get_db),
    mode: Literal["auto", "personal", "collaborative"] = Query(default="auto"),
    limit: int = Query(default=10, ge=1, le=30),
    created_within_days: int | None = Query(default=30, ge=1, le=365),
    max_stars: int | None = Query(default=500, ge=1, le=100_000),
    min_score: float = Query(default=0.05, ge=0.0, le=1.0),
    prefer_indie: bool = Query(default=True),
    commercial_research: bool = Query(default=True),
    min_similarity: float = Query(default=0.05, ge=0.0, le=1.0),
) -> dict[str, Any]:
    """
    mode=collaborative: Jaccard over authorized peer corpora (diagram CF, no LLM).
    mode=personal: GitHub Search + profile topics.
    mode=auto: collaborative when peers exist, else personal.
    """
    resolved = mode
    if mode == "auto":
        peers = PeerService(db).load_peer_sets(ctx)
        resolved = "collaborative" if peers else "personal"

    if resolved == "collaborative":
        payload = CollaborativeDiscoverService(db).discover(
            ctx,
            limit=limit,
            min_similarity=min_similarity,
        )
        payload["mode"] = "collaborative"
        return payload

    service = DiscoverService(db)
    result = service.discover(
        ctx,
        DiscoverQuery(
            limit=limit,
            created_within_days=created_within_days,
            max_stars=max_stars,
            min_score=min_score,
            prefer_indie=prefer_indie,
            commercial_research=commercial_research,
        ),
    )
    payload = service.to_dict(result)
    payload["mode"] = "personal"
    return payload
